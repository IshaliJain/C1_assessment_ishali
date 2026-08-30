# Data Generation Strategy

> **Status:** Implemented — CSVs generated  
> **Phase:** 3 — Sample Data Generation  
> **Generator:** `src/data_generation/generate_sample_data.py`  
> **Canonical references:** `cursor-workflow/spec.md`, `data-model.md`, `data-quality-strategy.md`

---

## Objective

Produce three deterministic, synthetic CSV files (`customers.csv`, `orders.csv`, `products.csv`) that match the assessment schemas, include only specified intentional data quality defects, contain no real PII, and pass automated validation before export.

---

## Dataset Sizes

| Dataset | Row count | Distinct primary keys |
|---------|-----------|----------------------|
| `products.csv` | **500** | 500 |
| `customers.csv` | **10,000** | 9,995 (5 IDs duplicated) |
| `orders.csv` | **100,000** | 99,990 (10 IDs duplicated) |

---

## Seed Parameters

| Parameter | Value |
|-----------|-------|
| **Global seed** | `20260830` |
| **Faker seed** | `Faker.seed(20260830)` |
| **NumPy RNG** | `numpy.random.default_rng(20260830 + offset)` per step |

### Sub-seed offsets

| Step | Offset | Purpose |
|------|--------|---------|
| Products | `+0` | Product attributes |
| Customers base | `+1` | Customer attributes |
| NULL email selection | `+2` | 50 row indices |
| Customer duplicate clones | `+3` | 5 clone source indices |
| Orders base | `+4` | Order attributes |
| NULL `customer_id` | `+5` | 100 row indices |
| NULL `product_id` | `+6` | 200 row indices |
| Orphan `customer_id` | `+7` | 50 row indices |
| Orphan `product_id` | `+8` | 30 row indices |
| Order duplicate clones | `+9` | 10 clone source indices |

### Libraries

| Library | Role |
|---------|------|
| **Faker** | Synthetic `customer_name`, `product_name` phrases |
| **pandas** | DataFrame generation, pandas validation, CSV export |
| **PySpark** | Optional Spark validation when Java runtime is available |
| **NumPy** | Deterministic random sampling |

---

## How Data Was Generated

### Execution

```bash
pip install -r requirements.txt
python src/data_generation/generate_sample_data.py
```

### Pipeline

1. **Products** — 500 clean rows (`product_id` 1–500)
2. **Customers base** — 9,995 clean rows (`customer_id` 1–9,995)
3. **Customer defects** — 50 NULL emails; append 5 exact clones → 10,000 rows
4. **Orders base** — 99,990 clean rows with valid FKs, amounts, dates, status/payment logic
5. **Order defects** — disjoint pools: 100 NULL `customer_id`, 200 NULL `product_id`, 50 orphan customers, 30 orphan products
6. **Order duplicates** — append 10 exact clones → 100,000 rows
7. **Validate** — pandas (required); PySpark (optional if Java available)
8. **Write** — `data/products.csv`, `data/customers.csv`, `data/orders.csv`

### Base data details

- **Emails:** `customer{id}@example.invalid` (non-routable; not real PII)
- **Names:** Faker-generated synthetic names
- **Products:** `{category} {Faker catch_phrase}`
- **Amounts:** `total_amount = ROUND(quantity × unit_price, 2)` on all rows
- **Dates:** No dates after `2026-08-30`; `order_date >= signup_date`
- **Status:** Completed 70% / Pending 20% / Cancelled 10%; Completed orders have `payment_date`

---

## Intentional Data Quality Defects

| Dataset | Issue | Required Count | Injection Method | Validation Method |
|---------|-------|----------------|------------------|-------------------|
| customers | NULL `email` | **50** | Set `email = NULL` on 50 pre-selected indices | `email IS NULL` count = 50 |
| customers | duplicate `customer_id` | **10 rows** | Clone 5 clean rows (not in NULL-email set) | `duplicated(keep=False)` count = 10 |
| orders | NULL `customer_id` | **100** | Set `customer_id = NULL` on dedicated indices | null count = 100 |
| orders | NULL `product_id` | **200** | Set `product_id = NULL` on dedicated indices | null count = 200 |
| orders | orphan `customer_id` | **50** | IDs `900001`–`900050` | non-null, not in customers = 50 |
| orders | orphan `product_id` | **30** | IDs `900001`–`900030` | non-null, not in products = 30 |
| orders | duplicate `order_id` | **20 rows** | Clone 10 clean rows (outside defect pools) | `duplicated(keep=False)` count = 20 |

**Total defective rows (assessment ~700):** 50 + 10 + 100 + 200 + 50 + 30 + 20 = **460** rows with at least one intentional defect (disjoint order defects; duplicates add paired rows).

---

## Defect Injection Strategy

Defects are injected **after** clean base generation using **disjoint index pools** on order rows. Duplicate rows are created by **exact row cloning**, never by generating new random rows.

---

## Validation Results (last run)

| Check | Expected | Actual | Status |
|-------|----------|--------|--------|
| products rows | 500 | 500 | PASS |
| customers rows | 10,000 | 10,000 | PASS |
| orders rows | 100,000 | 100,000 | PASS |
| NULL email | 50 | 50 | PASS |
| duplicate customer rows | 10 | 10 | PASS |
| NULL customer_id | 100 | 100 | PASS |
| NULL product_id | 200 | 200 | PASS |
| orphan customer_id | 50 | 50 | PASS |
| orphan product_id | 30 | 30 | PASS |
| duplicate order rows | 20 | 20 | PASS |
| BL amount mismatches | 0 | 0 | PASS |
| pandas validation | — | — | PASS |
| PySpark validation | — | skipped (no Java locally) | N/A |

### Output checksums (SHA-256)

| File | SHA-256 |
|------|---------|
| `products.csv` | `4d4eca2b63d0be56f9e340e30edade25a024d8b356e6977013756ea1156204ac` |
| `customers.csv` | `45a4d584077dba1c8a4cca8f5afff51d670d2e4f7d02ba20bdbd67959ae2e319` |
| `orders.csv` | `d29c1a2be8c37b012c673eec9b2183dca546b0e07c5ffb51225cd320457fc183` |

---

## Reproducibility

Regenerate identical CSVs:

```bash
python src/data_generation/generate_sample_data.py
```

Requirements: same code, `RANDOM_SEED = 20260830`, same dependency versions in `requirements.txt`.

**Note:** PySpark validation requires a Java runtime locally. Generation and pandas validation succeed without Java. On Databricks, PySpark validation runs automatically.

---

## Validation Before CSV Acceptance

The generator runs `validate_with_pandas()` before writing files and aborts on failure. Checks include row counts, column names, all intentional defect counts, referential integrity orphans, duplicate group sizes, and BL-01/02/03 guard checks on clean arithmetic and payment logic.

---

## Out of Scope

- Bronze / Silver / Gold pipeline code
- Intentional BL-01/02/03 defects
- Real PII
- DBFS/S3 upload (separate deployment step)
