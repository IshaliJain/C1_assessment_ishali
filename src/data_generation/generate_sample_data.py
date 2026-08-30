#!/usr/bin/env python3
"""Deterministic sample data generator for the Databricks Medallion assessment."""

from __future__ import annotations

import hashlib
import sys
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

# ---------------------------------------------------------------------------
# Constants (see DATA_GENERATION_NOTES.md)
# ---------------------------------------------------------------------------

RANDOM_SEED = 20260830

PRODUCT_COUNT = 500
CUSTOMER_BASE_COUNT = 9_995
CUSTOMER_TOTAL_COUNT = 10_000
ORDER_BASE_COUNT = 99_990
ORDER_TOTAL_COUNT = 100_000

NULL_EMAIL_COUNT = 50
CUSTOMER_DUP_CLONE_COUNT = 5  # 5 pairs -> 10 rows in duplicate groups

NULL_CUSTOMER_ID_COUNT = 100
NULL_PRODUCT_ID_COUNT = 200
ORPHAN_CUSTOMER_ID_COUNT = 50
ORPHAN_PRODUCT_ID_COUNT = 30
ORDER_DUP_CLONE_COUNT = 10  # 10 pairs -> 20 rows in duplicate groups

ORPHAN_CUSTOMER_ID_START = 900_001
ORPHAN_PRODUCT_ID_START = 900_001

REFERENCE_DATE = date(2026, 8, 30)
ORDER_DATE_MIN = date(2020, 1, 1)
SIGNUP_DATE_MIN = date(2018, 1, 1)
SIGNUP_DATE_MAX = date(2025, 12, 31)

CATEGORIES = ["Electronics", "Clothing", "Home", "Sports", "Books"]
COUNTRIES = ["US", "UK", "DE", "FR", "CA", "AU", "IN"]
SEGMENTS = ["Premium", "Standard", "Basic"]
SEGMENT_WEIGHTS = [0.20, 0.50, 0.30]
ORDER_STATUSES = ["Completed", "Pending", "Cancelled"]
ORDER_STATUS_WEIGHTS = [0.70, 0.20, 0.10]

PRODUCT_COLUMNS = [
    "product_id",
    "product_name",
    "category",
    "price",
    "cost",
    "stock_quantity",
    "reorder_level",
]
CUSTOMER_COLUMNS = [
    "customer_id",
    "customer_name",
    "email",
    "country",
    "signup_date",
    "customer_segment",
    "lifetime_value",
]
ORDER_COLUMNS = [
    "order_id",
    "customer_id",
    "order_date",
    "product_id",
    "quantity",
    "unit_price",
    "total_amount",
    "order_status",
    "payment_date",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"


def _money(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _rng(offset: int) -> np.random.Generator:
    return np.random.default_rng(RANDOM_SEED + offset)


def _select_indices(
    pool_size: int,
    count: int,
    seed_offset: int,
    excluded: set[int] | None = None,
) -> np.ndarray:
    excluded = excluded or set()
    available = np.array([i for i in range(pool_size) if i not in excluded], dtype=int)
    if count > len(available):
        raise ValueError(
            f"Cannot select {count} indices from pool of {len(available)} available rows."
        )
    return _rng(seed_offset).choice(available, size=count, replace=False)


def _random_dates(
    rng: np.random.Generator,
    min_date: date,
    max_date: date,
    size: int,
) -> list[date]:
    start = min_date.toordinal()
    end = max_date.toordinal()
    if end < start:
        raise ValueError(f"Invalid date range: {min_date} to {max_date}")
    ordinals = rng.integers(start, end + 1, size=size)
    return [date.fromordinal(int(o)) for o in ordinals]


def generate_products(fake: Faker) -> pd.DataFrame:
  rng = _rng(0)
  rows: list[dict] = []

  for product_id in range(1, PRODUCT_COUNT + 1):
    category = CATEGORIES[int(rng.integers(0, len(CATEGORIES)))]
    price = _money(rng.uniform(5.0, 500.0))
    cost = _money(price * rng.uniform(0.40, 0.75))
    rows.append(
      {
        "product_id": product_id,
        "product_name": f"{category} {fake.catch_phrase()}",
        "category": category,
        "price": price,
        "cost": cost,
        "stock_quantity": int(rng.integers(0, 1001)),
        "reorder_level": int(rng.integers(10, 101)),
      }
    )

  return pd.DataFrame(rows, columns=PRODUCT_COLUMNS)


def generate_customers_base(fake: Faker) -> pd.DataFrame:
  rng = _rng(1)
  rows: list[dict] = []
  segment_choices = np.array(SEGMENTS)

  for customer_id in range(1, CUSTOMER_BASE_COUNT + 1):
    segment = segment_choices[rng.choice(len(SEGMENTS), p=SEGMENT_WEIGHTS)]
    if segment == "Premium":
      base_lifetime = rng.uniform(5_000, 25_000)
    elif segment == "Standard":
      base_lifetime = rng.uniform(1_000, 8_000)
    else:
      base_lifetime = rng.uniform(100, 2_000)

    rows.append(
      {
        "customer_id": customer_id,
        "customer_name": fake.name(),
        "email": f"customer{customer_id}@example.invalid",
        "country": COUNTRIES[int(rng.integers(0, len(COUNTRIES)))],
        "signup_date": _random_dates(rng, SIGNUP_DATE_MIN, SIGNUP_DATE_MAX, 1)[0],
        "customer_segment": segment,
        "lifetime_value": _money(base_lifetime + rng.uniform(-100, 100)),
      }
    )

  return pd.DataFrame(rows, columns=CUSTOMER_COLUMNS)


def inject_customer_defects(customers: pd.DataFrame) -> pd.DataFrame:
  df = customers.copy()

  null_email_idx = _select_indices(CUSTOMER_BASE_COUNT, NULL_EMAIL_COUNT, seed_offset=2)
  df.loc[null_email_idx, "email"] = None

  excluded = set(null_email_idx.tolist())
  dup_source_idx = _select_indices(
    CUSTOMER_BASE_COUNT,
    CUSTOMER_DUP_CLONE_COUNT,
    seed_offset=3,
    excluded=excluded,
  )
  clones = df.iloc[dup_source_idx].copy()
  return pd.concat([df, clones], ignore_index=True)


def generate_orders_base(
  customers: pd.DataFrame,
  products: pd.DataFrame,
) -> pd.DataFrame:
  rng = _rng(4)
  signup_lookup = customers.set_index("customer_id")["signup_date"].to_dict()
  price_lookup = products.set_index("product_id")["price"].to_dict()

  customer_ids = rng.integers(1, CUSTOMER_BASE_COUNT + 1, size=ORDER_BASE_COUNT)
  product_ids = rng.integers(1, PRODUCT_COUNT + 1, size=ORDER_BASE_COUNT)
  quantities = rng.integers(1, 11, size=ORDER_BASE_COUNT)
  statuses = rng.choice(ORDER_STATUSES, size=ORDER_BASE_COUNT, p=ORDER_STATUS_WEIGHTS)

  order_dates: list[date] = []
  payment_dates: list[date | None] = []

  for i in range(ORDER_BASE_COUNT):
    customer_id = int(customer_ids[i])
    signup_date = signup_lookup[customer_id]
    min_order_date = max(signup_date, ORDER_DATE_MIN)
    order_date = _random_dates(rng, min_order_date, REFERENCE_DATE, 1)[0]
    order_dates.append(order_date)

    status = statuses[i]
    if status == "Completed":
      days_after = int(rng.integers(0, (REFERENCE_DATE - order_date).days + 1))
      payment_dates.append(order_date + timedelta(days=days_after))
    else:
      payment_dates.append(None)

  unit_prices = np.array([price_lookup[int(pid)] for pid in product_ids], dtype=float)
  total_amounts = np.array(
    [_money(q * p) for q, p in zip(quantities, unit_prices, strict=True)],
    dtype=float,
  )

  return pd.DataFrame(
    {
      "order_id": np.arange(1, ORDER_BASE_COUNT + 1, dtype=int),
      "customer_id": customer_ids.astype(int),
      "order_date": order_dates,
      "product_id": product_ids.astype(int),
      "quantity": quantities.astype(int),
      "unit_price": unit_prices,
      "total_amount": total_amounts,
      "order_status": statuses,
      "payment_date": payment_dates,
    },
    columns=ORDER_COLUMNS,
  )


def inject_order_defects(orders: pd.DataFrame) -> tuple[pd.DataFrame, set[int]]:
  df = orders.copy()
  excluded: set[int] = set()

  null_customer_idx = _select_indices(
    ORDER_BASE_COUNT, NULL_CUSTOMER_ID_COUNT, seed_offset=5, excluded=excluded
  )
  df.loc[null_customer_idx, "customer_id"] = pd.NA
  excluded.update(null_customer_idx.tolist())

  null_product_idx = _select_indices(
    ORDER_BASE_COUNT, NULL_PRODUCT_ID_COUNT, seed_offset=6, excluded=excluded
  )
  df.loc[null_product_idx, "product_id"] = pd.NA
  excluded.update(null_product_idx.tolist())

  orphan_customer_idx = _select_indices(
    ORDER_BASE_COUNT, ORPHAN_CUSTOMER_ID_COUNT, seed_offset=7, excluded=excluded
  )
  orphan_customer_ids = np.arange(
    ORPHAN_CUSTOMER_ID_START,
    ORPHAN_CUSTOMER_ID_START + ORPHAN_CUSTOMER_ID_COUNT,
    dtype=int,
  )
  df.loc[orphan_customer_idx, "customer_id"] = orphan_customer_ids
  excluded.update(orphan_customer_idx.tolist())

  orphan_product_idx = _select_indices(
    ORDER_BASE_COUNT, ORPHAN_PRODUCT_ID_COUNT, seed_offset=8, excluded=excluded
  )
  orphan_product_ids = np.arange(
    ORPHAN_PRODUCT_ID_START,
    ORPHAN_PRODUCT_ID_START + ORPHAN_PRODUCT_ID_COUNT,
    dtype=int,
  )
  df.loc[orphan_product_idx, "product_id"] = orphan_product_ids
  excluded.update(orphan_product_idx.tolist())

  return df, excluded


def inject_order_duplicates(orders: pd.DataFrame, excluded: set[int]) -> pd.DataFrame:
  dup_source_idx = _select_indices(
    ORDER_BASE_COUNT,
    ORDER_DUP_CLONE_COUNT,
    seed_offset=9,
    excluded=excluded,
  )
  clones = orders.iloc[dup_source_idx].copy()
  return pd.concat([orders, clones], ignore_index=True)


def _duplicate_group_row_count(df: pd.DataFrame, key: str) -> int:
  counts = df.groupby(key)[key].transform("count")
  return int((counts > 1).sum())


def validate_with_pandas(
  products: pd.DataFrame,
  customers: pd.DataFrame,
  orders: pd.DataFrame,
) -> None:
  assert len(products) == PRODUCT_COUNT
  assert len(customers) == CUSTOMER_TOTAL_COUNT
  assert len(orders) == ORDER_TOTAL_COUNT

  assert list(products.columns) == PRODUCT_COLUMNS
  assert list(customers.columns) == CUSTOMER_COLUMNS
  assert list(orders.columns) == ORDER_COLUMNS

  null_email = customers["email"].isna().sum()
  assert null_email == NULL_EMAIL_COUNT, f"NULL email count {null_email} != {NULL_EMAIL_COUNT}"

  customer_dup_rows = _duplicate_group_row_count(customers, "customer_id")
  assert customer_dup_rows == CUSTOMER_DUP_CLONE_COUNT * 2

  null_customer = orders["customer_id"].isna().sum()
  assert null_customer == NULL_CUSTOMER_ID_COUNT

  null_product = orders["product_id"].isna().sum()
  assert null_product == NULL_PRODUCT_ID_COUNT

  valid_customer_ids = set(customers["customer_id"].unique())
  valid_product_ids = set(products["product_id"].unique())

  orphan_customer = orders[
    orders["customer_id"].notna() & ~orders["customer_id"].isin(valid_customer_ids)
  ].shape[0]
  assert orphan_customer == ORPHAN_CUSTOMER_ID_COUNT

  orphan_product = orders[
    orders["product_id"].notna() & ~orders["product_id"].isin(valid_product_ids)
  ].shape[0]
  assert orphan_product == ORPHAN_PRODUCT_ID_COUNT

  order_dup_rows = _duplicate_group_row_count(orders, "order_id")
  assert order_dup_rows == ORDER_DUP_CLONE_COUNT * 2

  amount_delta = (orders["total_amount"] - orders["quantity"] * orders["unit_price"]).abs()
  bl_amount_failures = (amount_delta > 0.01).sum()
  assert bl_amount_failures == 0, f"BL-01 style amount mismatches: {bl_amount_failures}"

  payment_dates = pd.to_datetime(orders["payment_date"], errors="coerce")
  order_dates = pd.to_datetime(orders["order_date"], errors="coerce")
  bl_payment_before_order = (
    payment_dates.notna() & (payment_dates < order_dates)
  ).sum()
  assert bl_payment_before_order == 0

  bl_completed_without_payment = (
    (orders["order_status"] == "Completed") & orders["payment_date"].isna()
  ).sum()
  assert bl_completed_without_payment == 0

  assert products.isna().sum().sum() == 0
  assert customers.drop(columns=["email"]).isna().sum().sum() == 0


def validate_with_pyspark(
  products: pd.DataFrame,
  customers: pd.DataFrame,
  orders: pd.DataFrame,
) -> None:
  """Optional Spark validation when a Java runtime is available."""
  spark = (
    SparkSession.builder.appName("sample_data_validation")
    .master("local[*]")
    .config("spark.ui.showConsoleProgress", "false")
    .getOrCreate()
  )
  spark.sparkContext.setLogLevel("ERROR")

  try:
    products_sdf = spark.createDataFrame(products)
    customers_sdf = spark.createDataFrame(customers)
    orders_sdf = spark.createDataFrame(orders)

    assert products_sdf.count() == PRODUCT_COUNT
    assert customers_sdf.count() == CUSTOMER_TOTAL_COUNT
    assert orders_sdf.count() == ORDER_TOTAL_COUNT

    null_email = customers_sdf.filter(F.col("email").isNull()).count()
    assert null_email == NULL_EMAIL_COUNT

    valid_customer_ids = {
      row.customer_id for row in customers_sdf.select("customer_id").distinct().collect()
    }
    valid_product_ids = {
      row.product_id for row in products_sdf.select("product_id").distinct().collect()
    }

    orphan_customer = orders_sdf.filter(
      F.col("customer_id").isNotNull() & (~F.col("customer_id").isin(list(valid_customer_ids)))
    ).count()
    assert orphan_customer == ORPHAN_CUSTOMER_ID_COUNT

    orphan_product = orders_sdf.filter(
      F.col("product_id").isNotNull() & (~F.col("product_id").isin(list(valid_product_ids)))
    ).count()
    assert orphan_product == ORPHAN_PRODUCT_ID_COUNT
  finally:
    spark.stop()


def write_csv(df: pd.DataFrame, path: Path) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  export_df = df.copy()

  for column in export_df.columns:
    if "date" in column:
      export_df[column] = pd.to_datetime(export_df[column], errors="coerce").dt.strftime(
        "%Y-%m-%d"
      )

  for column in ["price", "cost", "lifetime_value", "unit_price", "total_amount"]:
    if column in export_df.columns:
      export_df[column] = export_df[column].map(
        lambda value: f"{float(value):.2f}" if pd.notna(value) else ""
      )

  export_df.to_csv(path, index=False, na_rep="")


def file_sha256(path: Path) -> str:
  digest = hashlib.sha256()
  with path.open("rb") as handle:
    for chunk in iter(lambda: handle.read(1024 * 1024), b""):
      digest.update(chunk)
  return digest.hexdigest()


def main() -> int:
  fake = Faker()
  Faker.seed(RANDOM_SEED)

  print(f"Generating sample data with seed {RANDOM_SEED}...")

  products = generate_products(fake)
  customers_base = generate_customers_base(fake)
  customers = inject_customer_defects(customers_base)
  orders_base = generate_orders_base(customers_base, products)
  orders_with_defects, defect_pool = inject_order_defects(orders_base)
  orders = inject_order_duplicates(orders_with_defects, defect_pool)

  print("Validating datasets with pandas...")
  validate_with_pandas(products, customers, orders)

  try:
    print("Validating datasets with PySpark...")
    validate_with_pyspark(products, customers, orders)
  except Exception as exc:  # noqa: BLE001 - surface Java/Spark availability clearly
    print(
      "PySpark validation skipped (Java runtime required for local Spark). "
      f"Reason: {exc}"
    )

  products_path = DATA_DIR / "products.csv"
  customers_path = DATA_DIR / "customers.csv"
  orders_path = DATA_DIR / "orders.csv"

  print(f"Writing {products_path}...")
  write_csv(products, products_path)
  print(f"Writing {customers_path}...")
  write_csv(customers, customers_path)
  print(f"Writing {orders_path}...")
  write_csv(orders, orders_path)

  print("Validation passed. Output checksums:")
  for path in (products_path, customers_path, orders_path):
    print(f"  {path.name}: sha256={file_sha256(path)}")

  print("Done.")
  return 0


if __name__ == "__main__":
  sys.exit(main())
