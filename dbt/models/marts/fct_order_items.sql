select
    i.order_item_key,
    i.order_id,
    i.line_number,
    i.product_id,
    p.category,
    i.seller_id,
    s.state as seller_state,
    o.order_date,
    o.is_revenue_order,
    i.price,
    i.freight_value
from {{ ref('stg_order_items') }} as i
inner join {{ ref('fct_orders') }} as o on i.order_id = o.order_id
inner join {{ ref('stg_products') }} as p on i.product_id = p.product_id
inner join {{ ref('stg_sellers') }} as s on i.seller_id = s.seller_id
