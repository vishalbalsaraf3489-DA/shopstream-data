-- Product. How many customers from each first-order month buy again, by months since.
with orders as (
    select
        customer_unique_id,
        date_trunc('month', order_date) as order_month,
        min(date_trunc('month', order_date)) over (partition by customer_unique_id) as cohort_month
    from {{ ref('fct_orders') }}
    where is_revenue_order
),

activity as (
    select
        cohort_month,
        date_diff('month', cohort_month, order_month) as months_since_first,
        count(distinct customer_unique_id) as active_customers
    from orders
    group by 1, 2
)

select
    cast(cohort_month as date) as cohort_month,
    months_since_first,
    active_customers,
    first_value(active_customers) over (
        partition by cohort_month order by months_since_first
    ) as cohort_size
from activity
