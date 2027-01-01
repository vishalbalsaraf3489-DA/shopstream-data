select
    order_id || '-' || order_item_id as order_item_key,
    order_id,
    order_item_id as line_number,
    product_id,
    seller_id,
    shipping_limit_date as shipping_limit_at,
    price,
    freight_value
from {{ latest_snapshot('order_items') }}
