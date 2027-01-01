-- Marketing
select
    s.session_date,
    s.channel,
    s.device,
    count(*) as sessions,
    count(*) filter (where s.viewed_product) as product_view_sessions,
    count(*) filter (where s.added_to_cart) as cart_sessions,
    count(*) filter (where s.started_checkout) as checkout_sessions,
    count(*) filter (where s.purchased) as purchase_sessions,
    coalesce(sum(o.revenue), 0) as revenue
from {{ ref('fct_sessions') }} as s
left join {{ ref('fct_orders') }} as o on s.order_id = o.order_id
group by 1, 2, 3
