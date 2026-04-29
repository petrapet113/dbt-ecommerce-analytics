{{ config(materialized='table') }}

-- One row per customer_unique_id (the actual person, not per-order key).
-- Aggregates lifetime metrics: total orders, total spent, first/last order.

with customers as (
    select * from {{ ref('stg_customers') }}
),

orders as (
    select * from {{ ref('stg_orders') }}
    where order_status not in ('canceled', 'unavailable')
),

items as (
    select * from {{ ref('stg_order_items') }}
),

customer_orders as (
    select
        c.customer_unique_id,
        o.order_id,
        o.order_purchased_at,
        sum(i.item_total) as order_value
    from customers c
    join orders o on c.customer_id = o.customer_id
    join items  i on o.order_id = i.order_id
    group by 1, 2, 3
),

aggregated as (
    select
        customer_unique_id,
        count(distinct order_id)                  as lifetime_orders,
        sum(order_value)                          as lifetime_value_brl,
        min(order_purchased_at)                   as first_order_at,
        max(order_purchased_at)                   as last_order_at
    from customer_orders
    group by 1
),

with_geo as (
    select
        a.*,
        c.customer_city,
        c.customer_state
    from aggregated a
    left join customers c
        on a.customer_unique_id = c.customer_unique_id
)

select * from with_geo
