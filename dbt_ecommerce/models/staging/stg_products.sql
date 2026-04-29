{{ config(materialized='view') }}

with products as (
    select * from {{ source('raw', 'products') }}
),

categories as (
    select
        product_category_name,
        product_category_name_english
    from {{ source('raw', 'product_category') }}
)

select
    p.product_id,
    coalesce(c.product_category_name_english, p.product_category_name, 'unknown') as category,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm
from products p
left join categories c
    on p.product_category_name = c.product_category_name
