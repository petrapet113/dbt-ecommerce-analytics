{{ config(materialized='view') }}

with source as (
    select * from {{ source('raw', 'order_payments') }}
)

select
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    cast(payment_value as decimal(10,2)) as payment_value
from source
