"""Tests for sample data generation and intentional DQ defect counts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data_generation.generate_sample_data import (
    DUPLICATE_CUSTOMER_ID_ROWS,
    DUPLICATE_ORDER_ID_ROWS,
    NULL_CUSTOMER_ID_COUNT,
    NULL_EMAIL_COUNT,
    NULL_PRODUCT_ID_COUNT,
    ORPHAN_CUSTOMER_ID_COUNT,
    ORPHAN_PRODUCT_ID_COUNT,
    RANDOM_SEED,
    TARGET_CUSTOMERS,
    TARGET_ORDERS,
    TARGET_PRODUCTS,
    generate_all,
)


@pytest.fixture
def sample_data(tmp_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return generate_all(tmp_path)


def test_row_counts(sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]) -> None:
    customers, orders, products = sample_data
    assert len(customers) == TARGET_CUSTOMERS
    assert len(orders) == TARGET_ORDERS
    assert len(products) == TARGET_PRODUCTS


def test_null_email_count(sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]) -> None:
    customers, _, _ = sample_data
    assert customers["email"].isna().sum() == NULL_EMAIL_COUNT


def test_duplicate_customer_id_rows(
    sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    customers, _, _ = sample_data
    dup_rows = customers[customers.duplicated(subset=["customer_id"], keep=False)]
    assert len(dup_rows) == DUPLICATE_CUSTOMER_ID_ROWS


def test_null_customer_id_count(
    sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, orders, _ = sample_data
    assert orders["customer_id"].isna().sum() == NULL_CUSTOMER_ID_COUNT


def test_null_product_id_count(
    sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, orders, _ = sample_data
    assert orders["product_id"].isna().sum() == NULL_PRODUCT_ID_COUNT


def test_orphan_customer_id_count(
    sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    customers, orders, _ = sample_data
    valid_ids = set(customers["customer_id"])
    orphans = orders[
        orders["customer_id"].notna() & ~orders["customer_id"].isin(valid_ids)
    ]
    assert len(orphans) == ORPHAN_CUSTOMER_ID_COUNT


def test_orphan_product_id_count(
    sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, orders, products = sample_data
    valid_ids = set(products["product_id"])
    orphans = orders[
        orders["product_id"].notna() & ~orders["product_id"].isin(valid_ids)
    ]
    assert len(orphans) == ORPHAN_PRODUCT_ID_COUNT


def test_duplicate_order_id_rows(
    sample_data: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame],
) -> None:
    _, orders, _ = sample_data
    dup_rows = orders[orders.duplicated(subset=["order_id"], keep=False)]
    assert len(dup_rows) == DUPLICATE_ORDER_ID_ROWS


def test_reproducibility(tmp_path: Path) -> None:
    first = generate_all(tmp_path / "run1")
    second = generate_all(tmp_path / "run2")
    assert first[0].equals(second[0])
    assert first[1].equals(second[1])
    assert first[2].equals(second[2])


def test_pyspark_reads_generated_csvs(tmp_path: Path) -> None:
    """Smoke test: PySpark local mode can read generated CSV files."""
    from pyspark.sql import SparkSession

    generate_all(tmp_path)
    spark = (
        SparkSession.builder.master("local[1]")
        .appName("env-setup-smoke-test")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    customers = spark.read.option("header", True).csv(str(tmp_path / "customers.csv"))
    orders = spark.read.option("header", True).csv(str(tmp_path / "orders.csv"))
    products = spark.read.option("header", True).csv(str(tmp_path / "products.csv"))

    assert customers.count() == TARGET_CUSTOMERS
    assert orders.count() == TARGET_ORDERS
    assert products.count() == TARGET_PRODUCTS

    spark.stop()
