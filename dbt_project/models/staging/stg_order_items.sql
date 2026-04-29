{{
    config(materialized='view')
}}

with source as (
    select * from {{ source('raw', 'order_items') }}
)

select
    order_id,
    item_id,
    cast(quantity as integer)        as quantity,
    cast(unit_price as integer)      as unit_price_vnd,
    cast(line_subtotal as integer)   as line_subtotal_vnd,
    cast(coalesce(discount_amt, 0) as integer) as discount_amt_vnd,
    cast(line_revenue as integer)    as line_revenue_vnd,
    cast(line_cogs as integer)       as line_cogs_vnd,
    line_revenue - line_cogs         as line_gross_margin_vnd

from source
where order_id is not null
  and item_id  is not null
  and quantity > 0
