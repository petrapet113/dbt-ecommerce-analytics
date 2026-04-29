"""
dlt ingest pipeline for the Brazilian E-Commerce dataset.

Reads the Olist e-commerce dataset (CSV files distributed via Kaggle)
and lands them in DuckDB under the `raw` schema. dbt then reads from
`raw.*` and builds staging + marts.

dlt (https://dlthub.com) is a Python-native, auto-schema, extract-and-load
framework. Compared to writing pandas-to-sql by hand, dlt gives:
  - Auto-typed schema inference
  - Idempotent loads (replace / merge / append modes)
  - Built-in incremental loading
  - Lineage metadata on every table
"""
from __future__ import annotations

import logging
from pathlib import Path

import dlt
import pandas as pd

logger = logging.getLogger(__name__)

# Brazilian E-Commerce Public Dataset by Olist
# https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
DATASET_DIR = Path(__file__).resolve().parent.parent / "data" / "olist"

# Map CSV files to logical resource names (these become tables in DuckDB).
RESOURCES = {
    "customers":   "olist_customers_dataset.csv",
    "orders":      "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products":    "olist_products_dataset.csv",
    "sellers":     "olist_sellers_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews":  "olist_order_reviews_dataset.csv",
    "geolocation":    "olist_geolocation_dataset.csv",
    "product_category": "product_category_name_translation.csv",
}


@dlt.source(name="olist_ecommerce")
def olist_source():
    """A dlt source that yields one resource per CSV in the Olist dataset."""
    for name, filename in RESOURCES.items():
        path = DATASET_DIR / filename
        if not path.exists():
            logger.warning("missing CSV: %s — skipping resource '%s'", path, name)
            continue
        yield dlt.resource(
            _read_csv(path),
            name=name,
            write_disposition="replace",  # full reload — simple for portfolio scope
        )


def _read_csv(path: Path):
    """Lazy-read a CSV in chunks so dlt can stream rather than load whole file."""
    chunksize = 50_000
    for chunk in pd.read_csv(path, chunksize=chunksize, low_memory=False):
        yield chunk.to_dict(orient="records")


def run() -> None:
    pipeline = dlt.pipeline(
        pipeline_name="olist_ecommerce",
        destination="duckdb",
        dataset_name="raw",
        progress="log",
    )
    info = pipeline.run(olist_source())
    logger.info("dlt run finished: %s", info)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()
