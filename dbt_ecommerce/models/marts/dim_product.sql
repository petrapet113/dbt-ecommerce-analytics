{{ config(materialized='table') }}

with products as (
    select * from {{ ref('stg_products') }}
),

items as (
    select
        product_id,
        count(*)                          as times_ordered,
        sum(item_total)                   as gross_revenue_brl,
        avg(item_price)                   as avg_unit_price,
        avg(freight_value)                as avg_freight_value
    from {{ ref('stg_order_items') }}
    group by 1
)

select
    p.product_id,
    p.category,
    p.product_weight_g,
    coalesce(i.times_ordered, 0)            as times_ordered,
    coalesce(i.gross_revenue_brl, 0)        as gross_revenue_brl,
    i.avg_unit_price,
    i.avg_freight_value
from products p
left join items i on p.product_id = i.product_id
