"""Entity-specific Bronze ingestion tasks."""

from __future__ import annotations

from pyspark.sql import SparkSession

from src.bronze.bronze_common import ingest_csv_to_bronze, qualify_table, resolve_source_path
from src.bronze.schemas import CUSTOMERS_SCHEMA, ORDERS_SCHEMA, PRODUCTS_SCHEMA

CUSTOMERS_SOURCE_FILE = "customers.csv"
CUSTOMERS_TABLE = "bronze_customers"

ORDERS_SOURCE_FILE = "orders.csv"
ORDERS_TABLE = "bronze_orders"

PRODUCTS_SOURCE_FILE = "products.csv"
PRODUCTS_TABLE = "bronze_products"


def ingest_customers(
    spark: SparkSession,
    catalog: str,
    bronze_schema: str,
    source_base_path: str,
) -> int:
    source_path = resolve_source_path(source_base_path, CUSTOMERS_SOURCE_FILE)
    target_table = qualify_table(catalog, bronze_schema, CUSTOMERS_TABLE)
    return ingest_csv_to_bronze(
        spark=spark,
        source_path=source_path,
        schema=CUSTOMERS_SCHEMA,
        target_table=target_table,
        source_file_name=CUSTOMERS_SOURCE_FILE,
        catalog=catalog,
        bronze_schema=bronze_schema,
        table_name=CUSTOMERS_TABLE,
    )


def ingest_orders(
    spark: SparkSession,
    catalog: str,
    bronze_schema: str,
    source_base_path: str,
) -> int:
    source_path = resolve_source_path(source_base_path, ORDERS_SOURCE_FILE)
    target_table = qualify_table(catalog, bronze_schema, ORDERS_TABLE)
    return ingest_csv_to_bronze(
        spark=spark,
        source_path=source_path,
        schema=ORDERS_SCHEMA,
        target_table=target_table,
        source_file_name=ORDERS_SOURCE_FILE,
        catalog=catalog,
        bronze_schema=bronze_schema,
        table_name=ORDERS_TABLE,
    )


def ingest_products(
    spark: SparkSession,
    catalog: str,
    bronze_schema: str,
    source_base_path: str,
) -> int:
    source_path = resolve_source_path(source_base_path, PRODUCTS_SOURCE_FILE)
    target_table = qualify_table(catalog, bronze_schema, PRODUCTS_TABLE)
    return ingest_csv_to_bronze(
        spark=spark,
        source_path=source_path,
        schema=PRODUCTS_SCHEMA,
        target_table=target_table,
        source_file_name=PRODUCTS_SOURCE_FILE,
        catalog=catalog,
        bronze_schema=bronze_schema,
        table_name=PRODUCTS_TABLE,
    )
