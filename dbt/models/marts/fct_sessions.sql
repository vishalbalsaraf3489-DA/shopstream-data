select
    session_id,
    min(event_ts) as started_at,
    cast(min(event_ts) as date) as session_date,
    any_value(device) as device,
    any_value(channel) as channel,
    max(customer_unique_id) as customer_unique_id,
    max(order_id) as order_id,
    count(*) as event_count,
    bool_or(event_type = 'product_view') as viewed_product,
    bool_or(event_type = 'add_to_cart') as added_to_cart,
    bool_or(event_type = 'checkout_start') as started_checkout,
    bool_or(event_type = 'purchase') as purchased
from {{ ref('stg_clickstream') }}
group by 1
