{{
    config(materialized='view')
}}

with source as (
    select * from {{ source('raw', 'menu_items') }}
)

select
    item_id,
    item_name,
    category,
    subcategory,
    cast(price_vnd as integer)                       as price_vnd,
    cast(cost_vnd as integer)                        as cost_vnd,
    price_vnd - cost_vnd                             as contribution_margin_vnd,
    round(100.0 * cost_vnd / price_vnd, 1)          as food_cost_pct,
    cast(prep_time_min as integer)                   as prep_time_min,
    cast(calories as integer)                        as calories,
    cast(is_active as boolean)                       as is_active,
    cast(launch_date as date)                        as launch_date,

    case
        when category in ('Combo','Sharing')         then 'Bundle'
        when category in ('Burgers','Fried Chicken','Pizza') then 'Main'
        when category = 'Sides'                      then 'Side'
        when category = 'Beverages'                  then 'Beverage'
        when category = 'Desserts'                   then 'Dessert'
        when category = 'Seasonal'                   then 'LTO'
        else 'Other'
    end as item_group

from source
