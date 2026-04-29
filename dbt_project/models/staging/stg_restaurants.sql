{{
    config(materialized='view')
}}

with source as (
    select * from {{ source('raw', 'restaurants') }}
)

select
    restaurant_id,
    name                                        as restaurant_name,
    city,
    district,
    address,
    format                                      as restaurant_format,
    cast(seating_capacity as integer)           as seating_capacity,
    cast(opening_date as date)                  as opening_date,
    area_manager,
    cast(perf_multiplier as decimal(4,2))       as perf_multiplier,

    -- region grouping
    case city
        when 'Ho Chi Minh City' then 'South'
        when 'Hanoi'            then 'North'
        when 'Da Nang'          then 'Central'
        else 'Other'
    end as region

from source
