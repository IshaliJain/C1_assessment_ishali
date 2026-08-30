"""
Deterministic sample data generator for the e-commerce Medallion pipeline assessment.

Produces customers.csv (~10,000 rows), orders.csv (~100,000 rows), and products.csv
(~500 rows) with intentional data quality defects per data-quality-strategy.md.
"""

from __future__ import annotations

import argparse
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import random

import pandas as pd

# Fixed seed for reproducibility (NFR-1)
RANDOM_SEED = 42

TARGET_CUSTOMERS = 10_000
TARGET_ORDERS = 100_000
TARGET_PRODUCTS = 500

# Intentional defect counts (assessment)
NULL_EMAIL_COUNT = 50
DUPLICATE_CUSTOMER_ID_ROWS = 10  # rows in duplicate groups (5 IDs × 2)
NULL_CUSTOMER_ID_COUNT = 100
NULL_PRODUCT_ID_COUNT = 200
ORPHAN_CUSTOMER_ID_COUNT = 50
ORPHAN_PRODUCT_ID_COUNT = 30
DUPLICATE_ORDER_ID_ROWS = 20  # rows in duplicate groups (10 IDs × 2)

CUSTOMER_SEGMENTS = ("Premium", "Standard", "Basic")
ORDER_STATUSES = ("Pending", "Completed", "Cancelled")
COUNTRIES = ("US", "UK", "DE", "FR", "CA", "AU", "IN", "JP")
CATEGORIES = ("Electronics", "Clothing", "Home", "Sports", "Books", "Beauty")


def _money(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _data_dir(output_dir: Path | None = None) -> Path:
    return output_dir if output_dir is not None else _repo_root() / "data"


def generate_products(rng: random.Random) -> pd.DataFrame:
    rows: list[dict] = []
    for product_id in range(1, TARGET_PRODUCTS + 1):
        price = _money(rng.uniform(5.0, 500.0))
        cost = _money(float(price) * rng.uniform(0.4, 0.8))
        rows.append(
            {
                "product_id": product_id,
                "product_name": f"Product {product_id}",
                "category": rng.choice(CATEGORIES),
                "price": price,
                "cost": cost,
                "stock_quantity": rng.randint(0, 500),
                "reorder_level": rng.randint(10, 100),
            }
        )
    return pd.DataFrame(rows)


def generate_customers(rng: random.Random) -> pd.DataFrame:
    duplicate_pairs = DUPLICATE_CUSTOMER_ID_ROWS // 2
    unique_ids_needed = TARGET_CUSTOMERS - duplicate_pairs

    rows: list[dict] = []
    for customer_id in range(1, unique_ids_needed + 1):
        signup = date(2018, 1, 1) + timedelta(days=rng.randint(0, 2000))
        rows.append(
            {
                "customer_id": customer_id,
                "customer_name": f"Customer {customer_id}",
                "email": f"customer{customer_id}@example.com",
                "country": rng.choice(COUNTRIES),
                "signup_date": signup,
                "customer_segment": rng.choice(CUSTOMER_SEGMENTS),
                "lifetime_value": _money(rng.uniform(100.0, 5000.0)),
            }
        )

    # Duplicate customer_id groups: first N IDs each appear twice (10 rows total)
    for customer_id in range(1, duplicate_pairs + 1):
        base = rows[customer_id - 1].copy()
        base["customer_name"] = f"Duplicate Customer {customer_id}"
        base["email"] = f"dup{customer_id}@example.com"
        rows.append(base)

    df = pd.DataFrame(rows)

    # NULL emails
    null_indices = rng.sample(range(len(df)), NULL_EMAIL_COUNT)
    df.loc[null_indices, "email"] = None

    return df


def generate_orders(
    rng: random.Random,
    customers: pd.DataFrame,
    products: pd.DataFrame,
) -> pd.DataFrame:
    duplicate_pairs = DUPLICATE_ORDER_ID_ROWS // 2
    unique_orders_needed = TARGET_ORDERS - duplicate_pairs

    valid_customer_ids = customers["customer_id"].tolist()
    valid_product_ids = products["product_id"].tolist()
    max_customer_id = max(valid_customer_ids)
    max_product_id = max(valid_product_ids)

    rows: list[dict] = []
    for order_id in range(1, unique_orders_needed + 1):
        customer_id = rng.choice(valid_customer_ids)
        product_id = rng.choice(valid_product_ids)
        order_date = date(2023, 1, 1) + timedelta(days=rng.randint(0, 730))
        quantity = rng.randint(1, 5)
        unit_price = _money(rng.uniform(10.0, 200.0))
        total_amount = _money(float(unit_price) * quantity)
        status = rng.choice(ORDER_STATUSES)
        payment_date = None
        if status == "Completed":
            payment_date = order_date + timedelta(days=rng.randint(0, 14))
        elif status == "Pending" and rng.random() < 0.3:
            payment_date = order_date + timedelta(days=rng.randint(1, 7))

        rows.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_date": order_date,
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "total_amount": total_amount,
                "order_status": status,
                "payment_date": payment_date,
            }
        )

    # Duplicate order_id groups (20 rows total)
    for order_id in range(1, duplicate_pairs + 1):
        base = rows[order_id - 1].copy()
        base["quantity"] = base["quantity"] + 1
        base["total_amount"] = _money(float(base["unit_price"]) * base["quantity"])
        rows.append(base)

    df = pd.DataFrame(rows)

    defect_indices = list(range(len(df)))
    rng.shuffle(defect_indices)
    offset = 0

    def take(count: int) -> list[int]:
        nonlocal offset
        selected = defect_indices[offset:offset + count]
        offset += count
        return selected

    # NULL customer_id
    for idx in take(NULL_CUSTOMER_ID_COUNT):
        df.at[idx, "customer_id"] = None

    # NULL product_id
    for idx in take(NULL_PRODUCT_ID_COUNT):
        df.at[idx, "product_id"] = None

    # Orphan customer_id (not in customers)
    for idx in take(ORPHAN_CUSTOMER_ID_COUNT):
        df.at[idx, "customer_id"] = max_customer_id + rng.randint(1, 1000)

    # Orphan product_id (not in products)
    for idx in take(ORPHAN_PRODUCT_ID_COUNT):
        df.at[idx, "product_id"] = max_product_id + rng.randint(1, 100)

    return df


def write_csvs(
    customers: pd.DataFrame,
    orders: pd.DataFrame,
    products: pd.DataFrame,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    customers.to_csv(output_dir / "customers.csv", index=False)
    orders.to_csv(output_dir / "orders.csv", index=False)
    products.to_csv(output_dir / "products.csv", index=False)


def generate_all(output_dir: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = random.Random(RANDOM_SEED)
    products = generate_products(rng)
    customers = generate_customers(rng)
    orders = generate_orders(rng, customers, products)
    data_dir = _data_dir(output_dir)
    write_csvs(customers, orders, products, data_dir)
    return customers, orders, products


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate assessment sample CSV files.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory for CSV output (default: repo data/)",
    )
    args = parser.parse_args()

    customers, orders, products = generate_all(args.output_dir)
    data_dir = _data_dir(args.output_dir)
    print(f"Generated {len(customers)} customers -> {data_dir / 'customers.csv'}")
    print(f"Generated {len(orders)} orders -> {data_dir / 'orders.csv'}")
    print(f"Generated {len(products)} products -> {data_dir / 'products.csv'}")


if __name__ == "__main__":
    main()
