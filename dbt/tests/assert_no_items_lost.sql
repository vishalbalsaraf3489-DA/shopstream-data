-- Joins must neither drop nor repeat order lines, and money must match the source.
with source_totals as (
    select count(*) as line_count, sum(price) as price, sum(freight_value) as freight
    from {{ ref('stg_order_items') }}
),

order_totals as (
    select sum(item_count) as line_count, sum(item_value) as price, sum(freight_value) as freight
    from {{ ref('fct_orders') }}
),

item_totals as (
    select count(*) as line_count, sum(price) as price, sum(freight_value) as freight
    from {{ ref('fct_order_items') }}
)

select s.*
from source_totals as s, order_totals as o, item_totals as i
where s.line_count != o.line_count or s.price != o.price or s.freight != o.freight
    or s.line_count != i.line_count or s.price != i.price or s.freight != i.freight
