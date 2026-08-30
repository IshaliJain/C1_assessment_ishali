# Data Model

## Entity Relationship Overview

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│  customers   │         │    orders    │         │   products   │
│──────────────│         │──────────────│         │──────────────│
│ customer_id PK│◄───┐   │ order_id PK  │   ┌───►│ product_id PK│
│ customer_name │    └───│ customer_id FK│   │   │ product_name │
│ email         │        │ product_id FK │───┘   │ category     │
│ country       │        │ order_date    │       │ price        │
│ signup_date   │        │ quantity      │       │ cost         │
│ customer_segment│      │ unit_price    │       │ stock_quantity│
│ lifetime_value│        │ total_amount  │       │ reorder_level │
└──────────────┘         │ order_status  │       └──────────────┘
                         │ payment_date  │
                         └──────────────┘

Relationship: orders.customer_id → customers.customer_id  (many-to-one)
Relationship: orders.product_id  → products.product_id   (many-to-one)
```

## Source Schemas

### customers

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| `customer_id` | INT | **Primary Key** | Unique customer identifier |
| `customer_name` | STRING | | Customer full name |
| `email` | STRING | Critical for DQ completeness | Contact email |
| `country` | STRING | | Country code or name |
| `signup_date` | DATE | | Registration date |
| `customer_segment` | STRING | Enum: Premium, Standard, Basic | Segment classification |
| `lifetime_value` | DECIMAL | | Source-system lifetime value (not computed) |

- **Expected volume:** ~10,000 rows
- **Grain:** One row per `customer_id` (source intent); 10 rows violate uniqueness

### orders

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| `order_id` | INT | **Primary Key** | Unique order identifier |
| `customer_id` | INT | **Foreign Key → customers.customer_id** | Ordering customer |
| `order_date` | DATE | | Date order placed |
| `product_id` | INT | **Foreign Key → products.product_id** | Product ordered |
| `quantity` | INT | | Units ordered |
| `unit_price` | DECIMAL | | Price per unit at order time |
| `total_amount` | DECIMAL | | Line total |
| `order_status` | STRING | Enum: Pending, Completed, Cancelled | Order state |
| `payment_date` | DATE | **Nullable** | Payment date when applicable |

- **Expected volume:** ~100,000 rows
- **Grain:** One row per `order_id` (source intent); 20 rows violate uniqueness

### products

| Column | Data Type | Constraints | Description |
|--------|-----------|-------------|-------------|
| `product_id` | INT | **Primary Key** | Unique product identifier |
| `product_name` | STRING | | Product name |
| `category` | STRING | | Product category |
| `price` | DECIMAL | | List price |
| `cost` | DECIMAL | | Unit cost |
| `stock_quantity` | INT | | Current stock |
| `reorder_level` | INT | | Reorder threshold |

- **Expected volume:** ~500 rows
- **Grain:** One row per `product_id`

## Primary and Foreign Keys

| Table | Primary Key | Foreign Keys |
|-------|-------------|--------------|
| customers | `customer_id` | — |
| products | `product_id` | — |
| orders | `order_id` | `customer_id` → customers.`customer_id`; `product_id` → products.`product_id` |

## Relationships

| From | To | Cardinality | Join key |
|------|-----|-------------|----------|
| orders | customers | N:1 | `orders.customer_id = customers.customer_id` |
| orders | products | N:1 | `orders.product_id = products.product_id` |

Gold and dashboard queries primarily traverse **orders → customers** and **orders → products**.

## Important Data Types

| Type | Columns | Notes |
|------|---------|-------|
| INT | IDs, quantities, stock | Must parse as integers in Silver type validation |
| STRING | Names, email, country, category, status, segment | Enum columns validated for allowed values (optional extension) |
| DATE | `signup_date`, `order_date`, `payment_date` | Parse failures flagged in Silver |
| DECIMAL | Monetary fields | Precision/scale consistent in Delta (e.g. DECIMAL(18,2)) |

## Expected Grain by Layer

| Layer | Table | Grain |
|-------|-------|-------|
| **Bronze** | `bronze_customers` | One row per CSV row (includes duplicates) |
| **Bronze** | `bronze_orders` | One row per CSV row (includes duplicates) |
| **Bronze** | `bronze_products` | One row per CSV row |
| **Silver** | `silver_customers` | One row per Bronze customer row; `is_valid` flag |
| **Silver** | `silver_orders` | One row per Bronze order row; `is_valid` flag |
| **Silver** | `silver_products` | One row per Bronze product row; `is_valid` flag |
| **Gold** | `gold_sales_by_product` | One row per `product_id` |
| **Gold** | `gold_revenue_by_customer` | One row per `customer_id` |
| **Gold** | `gold_customer_segmentation` | One row per `segment_type` (Premium/Standard/Basic) |

## Bronze / Silver / Gold Modelling Considerations

### Bronze

- Mirror source column names and values exactly.
- Add only technical metadata (`ingestion_timestamp`, `source_file_name`).
- No surrogate keys; use source `customer_id`, `order_id`, `product_id`.

### Silver

- Retain natural keys from source.
- Add `is_valid`, `dq_failure_reasons`, `validation_timestamp`.
- Do not drop invalid rows from physical storage.
- Customer email completeness applies at **customer** entity level.
- Order FK completeness and RI apply at **order** entity level.

### Gold

- Built only from **valid** Silver orders (and dimension joins to valid or all Silver dimension rows — see assumption in requirements).
- `lifetime_value_actual` is **derived**; distinct from source `lifetime_value`.
- `gold_customer_segmentation.segment_type` sourced from `customer_segment`.
- Product attributes in `gold_sales_by_product` joined from `silver_products` (valid products).

## Gold Output Schemas (logical)

### gold_sales_by_product

| Column | Type | Source |
|--------|------|--------|
| product_id | INT | orders / products |
| product_name | STRING | products |
| category | STRING | products |
| total_orders | BIGINT | COUNT orders |
| total_revenue | DECIMAL | SUM total_amount |
| avg_order_value | DECIMAL | total_revenue / total_orders |

### gold_revenue_by_customer

| Column | Type | Source |
|--------|------|--------|
| customer_id | INT | orders / customers |
| customer_name | STRING | customers |
| customer_segment | STRING | customers |
| total_orders | BIGINT | COUNT orders |
| total_revenue | DECIMAL | SUM total_amount |
| avg_order_value | DECIMAL | total_revenue / total_orders |
| lifetime_value_actual | DECIMAL | SUM total_amount (same as total_revenue at customer grain) |

### gold_customer_segmentation

| Column | Type | Source |
|--------|------|--------|
| segment_type | STRING | customer_segment |
| customer_count | BIGINT | COUNT DISTINCT customers |
| avg_revenue | DECIMAL | total_revenue / customer_count |
| total_revenue | DECIMAL | SUM of customer revenues |

## Intentional DQ Impact Summary

| Entity | Issue | Rows | Silver impact |
|--------|-------|------|---------------|
| customers | NULL email | 50 | `is_valid = FALSE`, completeness |
| customers | duplicate customer_id | 10 | All dup rows flagged, uniqueness |
| orders | NULL customer_id | 100 | completeness |
| orders | NULL product_id | 200 | completeness |
| orders | orphan customer_id | 50 | RI failure |
| orders | orphan product_id | 30 | RI failure |
| orders | duplicate order_id | 20 | uniqueness |
