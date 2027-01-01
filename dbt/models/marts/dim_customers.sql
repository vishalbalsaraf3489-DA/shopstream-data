-- One row per person. The source creates a new customer_id for every order.
with ranked as (
    select
        o.*,
        c.city,
        c.zip_code_prefix,
        row_number() over (
            partition by o.customer_unique_id order by o.purchased_at desc, o.order_id
        ) as recency
    from {{ ref('fct_orders') }} as o
    inner join {{ ref('stg_orders') }} as so on o.order_id = so.order_id
    inner join {{ ref('stg_customers') }} as c on so.customer_id = c.customer_id
)

select
    r.customer_unique_id,
    max(r.city) filter (where r.recency = 1) as city,
    max(r.customer_state) filter (where r.recency = 1) as state,
    max(g.latitude) filter (where r.recency = 1) as latitude,
    max(g.longitude) filter (where r.recency = 1) as longitude,
    min(r.order_date) as first_order_date,
    max(r.order_date) as last_order_date,
    count(*) filter (where r.is_revenue_order) as order_count,
    sum(r.revenue) as lifetime_revenue
from ranked as r
left join {{ ref('stg_geolocation') }} as g on r.zip_code_prefix = g.zip_code_prefix
group by 1
