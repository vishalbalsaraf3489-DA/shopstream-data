-- Finance
select
    order_date,
    count(*) as orders_placed,
    count(*) filter (where is_revenue_order) as revenue_orders,
    sum(item_value) filter (where is_revenue_order) as item_revenue,
    sum(freight_value) filter (where is_revenue_order) as freight_revenue,
    sum(revenue) as revenue
from {{ ref('fct_orders') }}
group by 1
