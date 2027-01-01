-- Finance
select
    cast(date_trunc('month', order_date) as date) as order_month,
    category,
    count(*) as items_sold,
    sum(price) as item_revenue
from {{ ref('fct_order_items') }}
where is_revenue_order
group by 1, 2
