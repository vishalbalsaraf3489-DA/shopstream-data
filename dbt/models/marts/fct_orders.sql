-- One row per order. Every other order metric is built from this table.
with items as (
    select
        order_id,
        count(*) as item_count,
        sum(price) as item_value,
        sum(freight_value) as freight_value
    from {{ ref('stg_order_items') }}
    group by 1
),

payments as (
    select order_id, sum(payment_value) as payment_value
    from {{ ref('stg_order_payments') }}
    group by 1
)

select
    o.order_id,
    c.customer_unique_id,
    c.state as customer_state,
    o.order_status,
    o.purchased_at,
    cast(o.purchased_at as date) as order_date,
    o.shipped_at,
    o.delivered_at,
    o.estimated_delivery_date,
    coalesce(i.item_count, 0) as item_count,
    coalesce(i.item_value, 0) as item_value,
    coalesce(i.freight_value, 0) as freight_value,
    coalesce(p.payment_value, 0) as payment_value,
    -- Revenue counts items plus freight, except for orders that were never fulfilled.
    o.order_status not in ('canceled', 'unavailable') as is_revenue_order,
    case
        when o.order_status in ('canceled', 'unavailable') then 0
        else coalesce(i.item_value, 0) + coalesce(i.freight_value, 0)
    end as revenue,
    case
        when o.order_status = 'delivered'
            then date_diff('day', cast(o.purchased_at as date), cast(o.delivered_at as date))
    end as delivery_days,
    case
        when o.order_status = 'delivered'
            then cast(o.delivered_at as date) > o.estimated_delivery_date
    end as is_late,
    r.review_score
from {{ ref('stg_orders') }} as o
inner join {{ ref('stg_customers') }} as c on o.customer_id = c.customer_id
left join items as i on o.order_id = i.order_id
left join payments as p on o.order_id = p.order_id
left join {{ ref('stg_order_reviews') }} as r on o.order_id = r.order_id
