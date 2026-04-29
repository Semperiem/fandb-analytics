{{
    config(materialized='table')
}}

-- Monthly menu performance mart
-- BCG classification, contribution margin, channel & region breakdown

with items as (
    select * from {{ ref('stg_order_items') }}
),

orders as (
    select
        order_id,
        order_date,
        year,
        month,
        restaurant_id,
        region,
        channel_group
    from {{ ref('int_order_enriched') }}
),

menu as (
    select * from {{ ref('stg_menu_items') }}
),

monthly_item AS (
    select
        o.year,
        o.month,
        i.item_id,
        o.region,
        o.channel_group,
        sum(i.quantity)                                     as units_sold,
        sum(i.line_revenue_vnd)                             as revenue_vnd,
        sum(i.line_cogs_vnd)                                as cogs_vnd,
        sum(i.line_gross_margin_vnd)                        as gross_margin_vnd,
        count(distinct i.order_id)                          as orders_with_item

    from items i
    join orders o on i.order_id = o.order_id
    group by 1,2,3,4,5
),

with_menu as (
    select
        m.*,
        mi.item_name,
        mi.category,
        mi.subcategory,
        mi.item_group,
        mi.price_vnd,
        mi.cost_vnd,
        mi.contribution_margin_vnd as unit_margin_vnd,
        mi.food_cost_pct,
        mi.prep_time_min,
        mi.is_active

    from monthly_item m
    join menu mi on m.item_id = mi.item_id
),

thresholds as (
    select
        year,
        month,
        avg(units_sold)    as avg_units,
        avg(unit_margin_vnd) as avg_margin
    from with_menu
    group by 1,2
),

classified as (
    select
        wm.*,
        t.avg_units,
        t.avg_margin,
        round(100.0 * wm.units_sold / sum(wm.units_sold) over (partition by wm.year, wm.month), 2) as menu_mix_pct,
        round(100.0 * wm.gross_margin_vnd / sum(wm.gross_margin_vnd) over (partition by wm.year, wm.month), 2) as margin_contribution_pct,
        case
            when wm.units_sold  >= t.avg_units  and wm.unit_margin_vnd >= t.avg_margin then 'Star'
            when wm.units_sold  >= t.avg_units  and wm.unit_margin_vnd <  t.avg_margin then 'Plowhorse'
            when wm.units_sold  <  t.avg_units  and wm.unit_margin_vnd >= t.avg_margin then 'Puzzle'
            else 'Dog'
        end as bcg_class

    from with_menu wm
    join thresholds t on wm.year = t.year and wm.month = t.month
)

select * from classified
order by year, month, gross_margin_vnd desc
