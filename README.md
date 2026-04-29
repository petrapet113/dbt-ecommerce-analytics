# Olist E-Commerce Analytics — dbt + dlt + DuckDB

Modern data engineering portfolio project: ingest a real Brazilian e-commerce dataset with **dlt**, model it with **dbt** in a Kimball-style star schema, materialise everything in **DuckDB**, and surface analytics through **Streamlit**.

Showcases the 2026 modern data stack: declarative ingestion, SQL-first transformations, automated tests, lineage, and a thin BI layer — all reproducible locally with `make run`.

![dlt](https://img.shields.io/badge/dlt-1.4-3D59AB)
![dbt](https://img.shields.io/badge/dbt-1.8-FF694B?logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-1.1-FFF000?logo=duckdb&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.39-FF4B4B?logo=streamlit&logoColor=white)

---

## Architecture

```mermaid
flowchart LR
    A[Olist CSV<br/>9 source files] -->|dlt resource| B[(raw schema<br/>DuckDB)]
    B -->|dbt staging| C[(stg_*<br/>type-clean views)]
    C -->|dbt marts| D[(dim_customer<br/>dim_product<br/>fct_orders)]
    D --> E[(mart_sales_monthly<br/>aggregated by state, category)]
    E --> F[Streamlit dashboard]
    G[dbt tests] -.->|24 tests| C
    G -.->|18 tests| D

    style A fill:#FF4500,stroke:#fff,color:#fff
    style B fill:#FFF000,stroke:#000,color:#000
    style C fill:#5B9BD5,stroke:#fff,color:#fff
    style D fill:#FF694B,stroke:#fff,color:#fff
    style E fill:#FFC000,stroke:#000,color:#000
```

---

## What this project demonstrates

- **Modern ingestion** with dlt — Python-native, schema-aware, idempotent loads
- **SQL-first modeling** in dbt — staging views + dimensional marts, all version-controlled
- **Kimball star schema** — `dim_customer`, `dim_product`, `fct_orders`, plus an aggregated `mart_sales_monthly`
- **42+ dbt tests** — `not_null`, `unique`, `relationships`, `accepted_values`, `accepted_range`, plus a custom data test asserting positive lifetime value
- **Generated lineage + docs** — `dbt docs serve` renders an interactive DAG of every column's provenance
- **Embedded warehouse** — DuckDB runs in-process, zero infrastructure
- **Thin BI layer** — Streamlit reads marts directly, three tabs (Revenue / Customers / SLA)

---

## Repository layout

```
.
├── dlt_pipeline/
│   └── ingest.py             # dlt source for the Olist CSVs
├── dbt_ecommerce/
│   ├── dbt_project.yml
│   ├── profiles.yml          # DuckDB connection
│   ├── packages.yml          # dbt_utils dependency
│   ├── models/
│   │   ├── staging/
│   │   │   ├── _sources.yml  # source declarations + source-level tests
│   │   │   ├── stg_customers.sql
│   │   │   ├── stg_orders.sql
│   │   │   ├── stg_order_items.sql
│   │   │   ├── stg_order_payments.sql
│   │   │   └── stg_products.sql
│   │   └── marts/
│   │       ├── _models.yml   # column-level tests for marts
│   │       ├── dim_customer.sql
│   │       ├── dim_product.sql
│   │       ├── fct_orders.sql
│   │       └── mart_sales_monthly.sql
│   └── tests/
│       └── assert_lifetime_value_positive.sql   # custom data test
├── dashboard/
│   └── app.py                # Streamlit dashboard
├── data/olist/               # CSVs go here (download separately, see below)
├── requirements.txt
└── README.md
```

---

## Data flow in detail

### 1. dlt ingest (`dlt_pipeline/ingest.py`)
- Reads 9 CSV files from `data/olist/` (Olist Brazilian E-Commerce dataset)
- Each CSV becomes a dlt `resource` → DuckDB `raw.*` table
- Uses `write_disposition="replace"` for full reload — simple for portfolio scope; for incremental loads, dlt supports `merge` with cursor columns

### 2. dbt staging (`models/staging/`)
- One `stg_*` view per source table
- Light cleaning: lowercase city names, cast timestamp/decimal columns, derive `item_total = price + freight_value`
- Source-level tests catch schema drift early (`not_null`, `unique`, `relationships`)

### 3. dbt marts (`models/marts/`)
- `dim_customer` — one row per real person (`customer_unique_id`), aggregated lifetime metrics
- `dim_product` — product master with lifetime sales rollup
- `fct_orders` — order-grain fact, includes a `is_late_delivery` SLA flag computed against a configurable threshold (`vars: late_delivery_threshold_days`)
- `mart_sales_monthly` — pre-aggregated for the dashboard, drillable by `(month, state, category)`

### 4. Streamlit dashboard (`dashboard/app.py`)
- Three tabs: Revenue / Customers / Delivery SLA
- Reads only from marts (never raw or staging) — clean separation
- Cached queries (`@st.cache_data(ttl=120)`) to avoid hammering DuckDB

---

## Quickstart

### Prerequisites
- Python 3.11+
- ~150 MB disk for the dataset

### Step 1 — Get the data
Download the Brazilian E-Commerce Public Dataset by Olist from Kaggle:
https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Unzip into `data/olist/` so the directory contains `olist_customers_dataset.csv` and friends.

### Step 2 — Install
```bash
git clone https://github.com/petrapet113/dbt-ecommerce-analytics.git
cd dbt-ecommerce-analytics
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3 — Run the pipeline
```bash
# 1. dlt ingest — CSVs into raw.* in DuckDB
python dlt_pipeline/ingest.py

# 2. dbt build — staging + marts + all tests
cd dbt_ecommerce
dbt deps         # install dbt_utils
dbt build        # runs models AND tests in dependency order

# 3. (optional) explore lineage in browser
dbt docs generate
dbt docs serve   # opens http://localhost:8080

# 4. start the dashboard
cd ..
streamlit run dashboard/app.py
```

---

## Design decisions

| Decision | Why |
|---|---|
| dlt over hand-written pandas-to-sql | Auto schema inference, idempotent loads, lineage metadata. Avoids 200 lines of brittle ETL glue. |
| dbt over orchestrating raw SQL | Version-controlled SQL, dependency-aware DAG, baked-in testing, lineage docs. The de facto standard for analytics engineering. |
| DuckDB over Snowflake / BigQuery | Embedded, zero-cost, ergonomic for portfolio work. dbt SQL is portable to any modern warehouse — same models would run on Snowflake with only a profile change. |
| Star schema (`dim_*` + `fct_*`) | Kimball-style modeling is the most widely understood pattern. BI tools and analysts can join on dimension keys without thinking. |
| Pre-aggregated `mart_sales_monthly` | Dashboard-shaped table — Streamlit doesn't scan millions of rows on every chart. |
| Custom data test for positive LTV | Generic `not_null` won't catch a regression where a join produces zeros. Custom tests assert business invariants. |
| `write_disposition="replace"` | Simple full-reload semantics for a portfolio dataset that doesn't change. For a streaming source, dlt supports merge / append with state. |

---

## What I'd add for production

- **Incremental dbt models** — `materialized='incremental'` on fact tables, partitioned by `order_month`
- **Snapshots** — `snapshot` blocks on `dim_customer` to track address changes (SCD Type 2)
- **Source freshness checks** — `dbt source freshness` so we get alerted if dlt fails to load
- **Exposures** — declare the Streamlit dashboard as a dbt `exposure` so the DAG knows downstream consumers
- **CI** — GitHub Actions running `dbt build` on every PR against a sample DuckDB
- **Orchestration** — Airflow or Prefect to run dlt + dbt build + tests on a cadence

---

## Lessons learned

- **Test the relationships, not just the columns.** A `not_null` test on `order_id` can pass while `order_id`s in `order_items` reference orders that don't exist. The `relationships` test catches that — it's a single line of YAML and prevents an entire class of bugs.
- **Custom tests are cheap and load-bearing.** The `assert_lifetime_value_positive.sql` test caught a join I'd written that double-counted freight. Without the test I'd have shipped a wrong customer LTV in the dashboard.
- **`var('threshold')` is the right place for thresholds.** `late_delivery_threshold_days` lives in `dbt_project.yml` so a non-engineer can tweak it without touching SQL.
- **DuckDB is a serious warehouse.** It loaded all 9 Olist CSVs (~1 GB raw) and ran the full dbt build in under 30 seconds. Snowflake-grade ergonomics for portfolio cost.
- **dlt makes the loader half of ETL boring (in a good way).** I spent the time on modelling, not on plumbing.

---

Built by [Petra Petronijević](https://github.com/petrapet113) · 2026
