-- Operations. Delivered orders only, by purchase month and customer state.
select
    cast(date_trunc('month', order_date) as date) as order_month,
    customer_state,
    count(*) as delivered_orders,
    count(*) filter (where is_late) as late_orders,
    -- Kept as totals so any grouping can be averaged correctly.
    count(delivery_days) as timed_orders,
    sum(delivery_days) as total_delivery_days,
    count(review_score) as reviewed_orders,
    sum(review_score) as total_review_score
from {{ ref('fct_orders') }}
where order_status = 'delivered'
group by 1, 2
