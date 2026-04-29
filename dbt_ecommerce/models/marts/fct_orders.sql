{{ config(materialized='table') }}

-- Order-grain fact table.
-- One row per order_id with key dollar metrics + delivery SLA flag.

with orders as (
    select * from {{ ref('stg_orders') }}
),

items_agg as (
    select
        order_id,
        count(*)            as item_count,
        sum(item_total)     as gross_value_brl,
        sum(freight_value)  as total_freight_brl
    from {{ ref('stg_order_items') }}
    group by 1
),

payments_agg as (
    select
        order_id,
        sum(payment_value)             as paid_amount_brl,
        max(payment_installments)      as max_installments
    from {{ ref('stg_order_payments') }}
    group by 1
)

select
    o.order_id,
    o.customer_id,
    o.order_status,
    o.order_purchased_at,
    o.order_delivered_customer_at,
    o.order_estimated_delivery_at,
    coalesce(i.item_count, 0)         as item_count,
    coalesce(i.gross_value_brl, 0)    as gross_value_brl,
    coalesce(i.total_freight_brl, 0)  as total_freight_brl,
    p.paid_amount_brl,
    p.max_installments,

    -- Delivery SLA flag: late if delivered more than X days after the estimated date.
    case
        when o.order_delivered_customer_at is null then null
        when datediff('day', o.order_estimated_delivery_at, o.order_delivered_customer_at)
             > {{ var('late_delivery_threshold_days') }}
        then true
        else false
    end as is_late_delivery,

    datediff('day', o.order_purchased_at, o.order_delivered_customer_at) as days_to_delivery

from orders o
left join items_agg    i on o.order_id = i.order_id
left join payments_agg p on o.order_id = p.order_id
