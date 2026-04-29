{{
    config(materialized='table')
}}

-- Customer RFM mart — refreshed monthly
-- Used for CRM targeting, loyalty tier decisions, churn prediction input

with orders as (
    select * from {{ ref('stg_orders') }}
    where customer_id is not null
),

snapshot_date as (
    select max(order_date) as analysis_date from orders
),

customer_summary as (
    select
        o.customer_id,
        count(distinct o.order_id)                                              as frequency,
        sum(o.total_vnd)                                                        as monetary_vnd,
        round(avg(o.total_vnd), 0)                                              as avg_order_value_vnd,
        max(o.order_date)                                                        as last_order_date,
        min(o.order_date)                                                        as first_order_date,
        date_diff('day', max(o.order_date), (select analysis_date from snapshot_date)) as recency_days,
        date_diff('day', min(o.order_date), max(o.order_date))                  as tenure_days,
        count(distinct o.restaurant_id)                                          as restaurants_visited,
        count(distinct o.channel)                                                as channels_used,
        -- order pattern
        count(*) filter (where o.channel_group = 'Digital')                     as digital_orders,
        count(*) filter (where o.order_type = 'Dine-in')                        as dinein_orders,
        round(avg(o.n_items), 2)                                                as avg_basket_size

    from orders o
    group by 1
),

rfm_scores as (
    select
        *,
        ntile(5) over (order by recency_days  desc) as r_score,
        ntile(5) over (order by frequency     asc)  as f_score,
        ntile(5) over (order by monetary_vnd  asc)  as m_score
    from customer_summary
),

segmented as (
    select
        *,
        concat(r_score::varchar, f_score::varchar, m_score::varchar) as rfm_cell,
        round((r_score + f_score + m_score) / 3.0, 2)               as rfm_score,
        case
            when r_score = 5 and f_score = 5 and m_score >= 4  then 'Champion'
            when r_score >= 4 and f_score >= 4                  then 'Loyal'
            when r_score >= 4 and f_score between 2 and 3       then 'Potential Loyalist'
            when r_score >= 4 and f_score = 1                   then 'New Customer'
            when r_score = 3 and f_score >= 3                   then 'At Risk'
            when r_score = 3 and f_score <= 2                   then 'Needs Attention'
            when r_score <= 2 and f_score >= 4                  then 'Cannot Lose Them'
            when r_score = 2 and f_score between 2 and 3        then 'Hibernating'
            else                                                      'Lost'
        end as rfm_segment

    from rfm_scores
),

with_profile as (
    select
        s.*,
        c.full_name,
        c.gender,
        c.age_group,
        c.city,
        c.region,
        c.loyalty_tier,
        c.is_loyalty_member,
        c.preferred_channel,
        c.registration_date

    from segmented s
    join {{ ref('stg_customers') }} c on s.customer_id = c.customer_id
)

select * from with_profile
order by monetary_vnd desc
