{{
    config(materialized='view')
}}

with orders as (
    select * from {{ ref('stg_orders') }}
),

restaurants as (
    select * from {{ ref('stg_restaurants') }}
),

customers as (
    select * from {{ ref('stg_customers') }}
),

order_item_agg as (
    select
        order_id,
        sum(line_revenue_vnd)       as net_revenue_vnd,
        sum(line_cogs_vnd)          as total_cogs_vnd,
        sum(line_gross_margin_vnd)  as gross_margin_vnd,
        count(distinct item_id)     as distinct_skus
    from {{ ref('stg_order_items') }}
    group by 1
)

select
    o.order_id,
    o.order_date,
    o.order_datetime,
    o.order_hour,
    o.day_of_week,
    o.year,
    o.month,
    o.quarter,
    o.channel,
    o.channel_group,
    o.order_type,
    o.n_items,
    o.discount_pct,
    o.payment_method,

    -- restaurant context
    r.restaurant_id,
    r.restaurant_name,
    r.city,
    r.district,
    r.region,
    r.restaurant_format,
    r.seating_capacity,
    r.area_manager,

    -- customer context (may be null for anonymous orders)
    c.customer_id,
    c.gender,
    c.age_group,
    c.loyalty_tier,
    c.is_loyalty_member,

    -- financials
    o.subtotal_vnd,
    o.delivery_fee_vnd,
    o.tax_vnd,
    o.total_vnd,
    ia.net_revenue_vnd,
    ia.total_cogs_vnd,
    ia.gross_margin_vnd,
    round(100.0 * ia.gross_margin_vnd / nullif(ia.net_revenue_vnd, 0), 2) as gp_margin_pct,

    -- flags
    o.discount_pct > 0 as is_discounted,
    o.order_type = 'Delivery' as is_delivery

from orders o
left join restaurants r on o.restaurant_id = r.restaurant_id
left join customers   c on o.customer_id   = c.customer_id
left join order_item_agg ia on o.order_id  = ia.order_id
