{{
    config(materialized='view')
}}

with source as (
    select * from {{ source('raw', 'orders') }}
),

cleaned as (
    select
        order_id,
        restaurant_id,

        -- nullable: anonymous orders have no customer
        nullif(customer_id, '')                    as customer_id,

        cast(order_date as date)                   as order_date,
        cast(order_datetime as timestamp)          as order_datetime,
        order_hour,
        day_of_week,
        channel,
        order_type,

        -- financials (all in VND)
        cast(subtotal_vnd as integer)              as subtotal_vnd,
        cast(coalesce(discount_pct, 0) as decimal(5,2)) as discount_pct,
        cast(coalesce(delivery_fee_vnd, 0) as integer)  as delivery_fee_vnd,
        cast(coalesce(tax_vnd, 0) as integer)      as tax_vnd,
        cast(total_vnd as integer)                 as total_vnd,

        payment_method,
        cast(n_items as integer)                   as n_items,

        -- derived
        case
            when channel in ('GrabFood','ShopeeFood','Direct App') then 'Digital'
            else 'In-Store'
        end as channel_group,

        extract(year  from cast(order_date as date)) as year,
        extract(month from cast(order_date as date)) as month,
        extract(quarter from cast(order_date as date)) as quarter

    from source
    where order_id is not null
      and total_vnd > 0
)

select * from cleaned
