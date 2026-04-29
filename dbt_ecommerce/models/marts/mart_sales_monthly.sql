{{ config(materialized='table') }}

-- Monthly sales mart for the dashboard.
-- One row per (month, customer_state, category) — drillable in Streamlit.

with orders as (
    select * from {{ ref('fct_orders') }}
),

customers as (
    select * from {{ ref('stg_customers') }}
),

items as (
    select * from {{ ref('stg_order_items') }}
),

products as (
    select * from {{ ref('stg_products') }}
)

select
    date_trunc('month', o.order_purchased_at)  as order_month,
    c.customer_state,
    p.category,

    count(distinct o.order_id)                  as orders,
    count(distinct c.customer_unique_id)        as unique_customers,
    sum(i.item_total)                           as gross_revenue_brl,
    avg(i.item_total)                           as avg_item_value_brl,
    sum(case when o.is_late_delivery then 1 else 0 end) as late_deliveries,

    -- delivery SLA: % of orders delivered on time
    1 - (cast(sum(case when o.is_late_delivery then 1 else 0 end) as double)
         / nullif(count(distinct o.order_id), 0))
        as on_time_delivery_rate

from orders o
join customers c on o.customer_id = c.customer_id
join items     i on o.order_id    = i.order_id
join products  p on i.product_id  = p.product_id
where o.order_status not in ('canceled', 'unavailable')
group by 1, 2, 3
