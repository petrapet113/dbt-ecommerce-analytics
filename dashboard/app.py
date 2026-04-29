"""
Streamlit dashboard for the dbt e-commerce marts.

Reads from the Gold/marts layer of the DuckDB warehouse. Three tabs:
  1. Revenue overview — monthly trend, top categories, top states
  2. Customer cohort — retention + LTV distribution
  3. Delivery SLA — on-time vs late, drill by state and category
"""
from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

DUCKDB_PATH = os.environ.get("DUCKDB_PATH", str(Path(__file__).resolve().parent.parent / "warehouse.duckdb"))

st.set_page_config(page_title="Olist E-Commerce Analytics", page_icon="📦", layout="wide")
st.title("Olist E-Commerce — dbt + dlt + DuckDB")
st.caption("Brazilian e-commerce analytics. Pipeline: dlt ingest → dbt staging+marts → DuckDB → Streamlit.")


@st.cache_data(ttl=120)
def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    conn = duckdb.connect(DUCKDB_PATH, read_only=True)
    try:
        return conn.execute(sql, params).fetch_df()
    finally:
        conn.close()


tab_revenue, tab_customer, tab_sla = st.tabs(["Revenue", "Customers", "Delivery SLA"])


# ── REVENUE TAB ─────────────────────────────────────────────────────────
with tab_revenue:
    st.subheader("Monthly revenue trend")
    monthly = query("""
        select order_month, sum(gross_revenue_brl) as revenue
        from main_marts.mart_sales_monthly
        group by 1
        order by 1
    """)
    if not monthly.empty:
        st.line_chart(monthly.set_index("order_month")["revenue"])

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top 10 categories by revenue")
        top_cat = query("""
            select category, sum(gross_revenue_brl) as revenue
            from main_marts.mart_sales_monthly
            group by 1
            order by revenue desc
            limit 10
        """)
        st.bar_chart(top_cat.set_index("category")["revenue"])
    with col2:
        st.subheader("Top 10 states by revenue")
        top_state = query("""
            select customer_state, sum(gross_revenue_brl) as revenue
            from main_marts.mart_sales_monthly
            group by 1
            order by revenue desc
            limit 10
        """)
        st.bar_chart(top_state.set_index("customer_state")["revenue"])


# ── CUSTOMER TAB ────────────────────────────────────────────────────────
with tab_customer:
    st.subheader("Lifetime Value distribution")
    ltv = query("select lifetime_value_brl from main_marts.dim_customer where lifetime_value_brl > 0")
    if not ltv.empty:
        st.bar_chart(pd.cut(ltv["lifetime_value_brl"], bins=10).value_counts().sort_index())

    st.subheader("Repeat-customer rate")
    repeat = query("""
        select
            count(case when lifetime_orders >= 2 then 1 end) * 1.0 / count(*) as repeat_rate
        from main_marts.dim_customer
    """)
    if not repeat.empty:
        st.metric("Repeat rate", f"{repeat['repeat_rate'][0] * 100:.1f}%")

    st.subheader("Top 25 customers by LTV")
    top_cust = query("""
        select customer_unique_id, customer_state, lifetime_orders, lifetime_value_brl
        from main_marts.dim_customer
        order by lifetime_value_brl desc
        limit 25
    """)
    st.dataframe(top_cust, use_container_width=True, hide_index=True)


# ── SLA TAB ─────────────────────────────────────────────────────────────
with tab_sla:
    st.subheader("On-time delivery rate by state")
    sla = query("""
        select customer_state,
               sum(orders)            as total_orders,
               sum(late_deliveries)   as late,
               1 - (sum(late_deliveries) * 1.0 / nullif(sum(orders), 0)) as on_time_rate
        from main_marts.mart_sales_monthly
        group by 1
        order by on_time_rate desc
    """)
    st.dataframe(sla, use_container_width=True, hide_index=True)

    st.subheader("Late deliveries trend (top categories)")
    late_trend = query("""
        select order_month, category, sum(late_deliveries) as late
        from main_marts.mart_sales_monthly
        where category in (
            select category
            from main_marts.mart_sales_monthly
            group by 1
            order by sum(orders) desc
            limit 5
        )
        group by 1, 2
        order by 1
    """)
    if not late_trend.empty:
        pivot = late_trend.pivot_table(index="order_month", columns="category", values="late", aggfunc="sum").fillna(0)
        st.line_chart(pivot)
