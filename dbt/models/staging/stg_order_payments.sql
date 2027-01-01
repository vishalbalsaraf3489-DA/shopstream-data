select
    order_id || '-' || payment_sequential as payment_key,
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value
from {{ latest_snapshot('order_payments') }}
