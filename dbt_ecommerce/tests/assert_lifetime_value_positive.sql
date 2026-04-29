-- Custom data test: every customer in dim_customer should have positive lifetime value.
-- A failing row means we computed a negative or zero LTV — likely a join bug
-- between customers, orders, and order_items.

select
    customer_unique_id,
    lifetime_orders,
    lifetime_value_brl
from {{ ref('dim_customer') }}
where lifetime_value_brl <= 0
