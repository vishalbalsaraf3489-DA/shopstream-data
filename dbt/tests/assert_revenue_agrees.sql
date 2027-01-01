-- Every revenue total must agree with fct_orders.
with totals as (
    select
        (select sum(revenue) from {{ ref('fct_orders') }}) as orders,
        (select sum(revenue) from {{ ref('mart_daily_revenue') }}) as daily,
        (select sum(lifetime_revenue) from {{ ref('dim_customers') }}) as customers
)

select * from totals where orders != daily or orders != customers
