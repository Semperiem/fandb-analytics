{{
    config(materialized='table')
}}

-- Daily KPI mart — one row per restaurant per day
-- Powers operational dashboards and WoW/MoM alerts

with orders as (
    select * from {{ ref('int_order_enriched') }}
),

date_dim as (
    select * from {{ source('raw', 'dim_date') }}
),

daily_agg as (
    select
        order_date                          as date,
        restaurant_id,
        restaurant_name,
        city,
        region,
        area_manager,
        seating_capacity,

        count(distinct order_id)            as total_orders,
        count(distinct customer_id)         as unique_customers,
        sum(total_vnd)                      as gross_revenue_vnd,
        sum(net_revenue_vnd)                as net_revenue_vnd,
        sum(gross_margin_vnd)               as gross_margin_vnd,
        sum(total_cogs_vnd)                 as total_cogs_vnd,
        round(avg(total_vnd), 0)            as avg_check_vnd,
        round(avg(n_items), 2)              as avg_items_per_order,
        sum(delivery_fee_vnd)               as delivery_fees_collected_vnd,
        count(*) filter (where is_discounted) as discounted_orders,
        count(*) filter (where is_delivery)   as delivery_orders,
        count(*) filter (where channel = 'Walk-in') as walkin_orders,
        round(100.0 * count(*) filter (where is_delivery)
              / nullif(count(*), 0), 1)     as delivery_mix_pct

    from orders
    group by 1,2,3,4,5,6,7
),

enriched as (
    select
        d.*,
        dd.is_weekend,
        dd.is_holiday,
        dd.holiday_name,
        dd.fiscal_period,
        dd.week_of_year,

        -- rolling 7-day average revenue
        round(avg(d.gross_revenue_vnd) over (
            partition by d.restaurant_id
            order by d.date
            rows between 6 preceding and current row
        ), 0) as revenue_7d_avg,

        -- WoW comparison (same weekday, prior week)
        lag(d.gross_revenue_vnd, 7) over (
            partition by d.restaurant_id order by d.date
        ) as revenue_same_dow_prev_week,

        -- MoM (prior 30 days)
        lag(d.gross_revenue_vnd, 30) over (
            partition by d.restaurant_id order by d.date
        ) as revenue_30d_ago

    from daily_agg d
    left join date_dim dd on d.date = cast(dd.date as date)
)

select
    *,
    round(100.0 * (gross_revenue_vnd - revenue_same_dow_prev_week)
          / nullif(revenue_same_dow_prev_week, 0), 1) as wow_revenue_pct,
    round(100.0 * (gross_revenue_vnd - revenue_30d_ago)
          / nullif(revenue_30d_ago, 0), 1)            as mom_revenue_pct
from enriched
order by date, restaurant_id
