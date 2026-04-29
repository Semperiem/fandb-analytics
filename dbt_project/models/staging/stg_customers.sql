{{
    config(materialized='view')
}}

with source as (
    select * from {{ source('raw', 'customers') }}
)

select
    customer_id,
    full_name,
    gender,
    age_group,
    city,
    cast(registration_date as date)  as registration_date,
    preferred_channel,
    cast(is_loyalty_member as boolean) as is_loyalty_member,
    loyalty_tier,

    case city
        when 'Ho Chi Minh City' then 'South'
        when 'Hanoi'            then 'North'
        when 'Da Nang'          then 'Central'
        else 'Other'
    end as region

from source
where customer_id is not null
