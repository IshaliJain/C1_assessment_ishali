# Data Quality Strategy

## Overview

Silver layer validates source data against completeness, uniqueness, referential integrity, type validation, and business-logic rules. Invalid records are **flagged and retained**; Gold consumes valid records only. Each run produces **pass/fail percentage metrics**.

## Required Quality Checks (Assessment)

| Category | Assessment requirement | Applies to |
|----------|------------------------|------------|
| Completeness | No NULLs in `email`, `customer_id`, `product_id` | customers (`email`); orders (`customer_id`, `product_id`) |
| Uniqueness | Duplicate `order_id`, duplicate `customer_id` | orders; customers |
| Referential integrity | `customer_id` → customers; `product_id` → products | orders |
| Type validation | Expected types and parse behaviour | all entities |
| Business logic | `05_quality_business_logic.py` | primarily orders |

---

## Rule Catalogue

### Completeness Rules

| Rule ID | Rule name | Entity | Column(s) | Condition | Failure code |
|---------|-----------|--------|-----------|-----------|--------------|
| C-01 | Customer email not null | customers | `email` | `email IS NULL` | `NULL_EMAIL` |
| C-02 | Order customer_id not null | orders | `customer_id` | `customer_id IS NULL` | `NULL_CUSTOMER_ID` |
| C-03 | Order product_id not null | orders | `product_id` | `product_id IS NULL` | `NULL_PRODUCT_ID` |

**Assessment-supported:** Explicitly listed critical fields.

### Uniqueness Rules

| Rule ID | Rule name | Entity | Column | Condition | Failure code |
|---------|-----------|--------|--------|-----------|--------------|
| U-01 | Unique customer_id | customers | `customer_id` | Count > 1 per `customer_id` | `DUPLICATE_CUSTOMER_ID` |
| U-02 | Unique order_id | orders | `order_id` | Count > 1 per `order_id` | `DUPLICATE_ORDER_ID` |

**Behaviour:** All rows in a duplicate key group are flagged (assumption — no silent dedup).

### Referential Integrity Rules

| Rule ID | Rule name | Entity | Column | Condition | Failure code |
|---------|-----------|--------|--------|-----------|--------------|
| RI-01 | Customer exists | orders | `customer_id` | `customer_id` NOT IN customers.customer_id set (and NOT NULL) | `RI_CUSTOMER_NOT_FOUND` |
| RI-02 | Product exists | orders | `product_id` | `product_id` NOT IN products.product_id set (and NOT NULL) | `RI_PRODUCT_NOT_FOUND` |

**RI lookup set:** Distinct IDs from Bronze customer/product tables (assumption — detects orphans even when dimension row is invalid).

### Type Validation Rules

| Rule ID | Rule name | Entity | Column(s) | Expected type | Failure code |
|---------|-----------|--------|-----------|---------------|--------------|
| T-01 | Integer IDs and quantities | all | ID/qty columns | INT | `TYPE_INVALID_INT` |
| T-02 | Decimal amounts | customers, orders, products | monetary columns | DECIMAL | `TYPE_INVALID_DECIMAL` |
| T-03 | Date columns | customers, orders | date columns | DATE | `TYPE_INVALID_DATE` |
| T-04 | String columns | all | STRING cols | parseable STRING | `TYPE_INVALID_STRING` |

**Note:** If Bronze read enforces types strictly, capture pre-coercion validation during Silver by comparing to raw Bronze string representation OR validate at generation time and re-check bounds in Silver. Implementation choice documented in design-notes.

### Business Logic Rules (05_quality_business_logic.py)

> **Label: Proposed assumptions** — Assessment names the file but does not list specific rules.

| Rule ID | Rule name | Entity | Condition | Failure code | Rationale |
|---------|-----------|--------|-----------|--------------|-----------|
| BL-01 | Amount consistency | orders | `ABS(total_amount - quantity * unit_price) > 0.01` | `BL_AMOUNT_MISMATCH` | Schema implies `total_amount` derives from qty × price |
| BL-02 | Payment after order | orders | `payment_date IS NOT NULL AND payment_date < order_date` | `BL_PAYMENT_BEFORE_ORDER` | Logical date ordering |
| BL-03 | Completed requires payment | orders | `order_status = 'Completed' AND payment_date IS NULL` | `BL_COMPLETED_NO_PAYMENT` | Status/payment consistency |

These are minimal and schema-derived. Additional rules require explicit approval.

---

## Expected Intentional Failures

| Rule ID | Expected fail rows (minimum) | Source |
|---------|------------------------------|--------|
| C-01 | 50 | Assessment |
| U-01 | 10 (all rows in duplicate groups) | Assessment — 10 duplicate IDs |
| C-02 | 100 | Assessment |
| C-03 | 200 | Assessment |
| RI-01 | 50 | Assessment |
| RI-02 | 30 | Assessment |
| U-02 | 20 (all rows in duplicate groups) | Assessment |
| BL-* | 0 unless generator introduces BL failures | Assumption — generator may add optional BL defects later |

**Overlap note:** One order row may fail multiple rules; `dq_failure_reasons` accumulates all applicable codes.

---

## Flagging Mechanism

| Field | Type | Description |
|-------|------|-------------|
| `is_valid` | BOOLEAN | `TRUE` only if zero failures |
| `dq_failure_reasons` | STRING | Delimited list of failure codes, e.g. `NULL_CUSTOMER_ID,RI_CUSTOMER_NOT_FOUND` |
| `validation_timestamp` | TIMESTAMP | UTC time of validation run |

**Assessment-supported:** Flag bad records; include quality result/reason field; do not silently delete.

Optional quarantine view:
```sql
-- Conceptual only — not implementation
SELECT * FROM silver_orders WHERE is_valid = FALSE;
```

---

## Quality Metrics

### Per-run summary table (`dq_validation_summary`)

| Column | Description |
|--------|-------------|
| `run_id` / `run_timestamp` | Pipeline run identifier |
| `table_name` | e.g. `silver_orders` |
| `rule_id` | e.g. `C-02` |
| `rule_name` | Human-readable |
| `total_rows` | Rows evaluated |
| `failed_rows` | Rows failing this rule |
| `passed_rows` | `total_rows - failed_rows` (row may fail multiple rules) |
| `fail_pct` | `failed_rows / total_rows * 100` |
| `pass_pct` | `passed_rows / total_rows * 100` |

### Per-table rollup

| Metric | Formula |
|--------|---------|
| Table pass rate | `COUNT(is_valid=TRUE) / COUNT(*) * 100` |
| Rule fail rate | Per rule above |

### Pass/fail thresholds

| Threshold | Value | Label |
|-----------|-------|-------|
| Fixed pass gate | **None specified** | Assessment |
| Reporting | Actual percentages reported | **Assumption** |
| Expected outcome | Measurable failures matching intentional issue counts | Assessment evidence |

---

## Silver Processing Order

1. Type validation (or validate at read)
2. Completeness
3. Uniqueness (requires full table scan / window)
4. Referential integrity (requires dimension tables)
5. Business logic (`05_quality_business_logic.py`)
6. Set `is_valid` and `dq_failure_reasons`
7. Write Silver tables
8. Compute and write DQ metrics

---

## Gold Consumption Rule

```text
Gold inputs = Silver tables WHERE is_valid = TRUE
```

Orders failing any rule are excluded from revenue and order-count aggregations.

---

## How Validation Results Will Be Tested

| Test | Method | Expected result |
|------|--------|-----------------|
| NULL email count | Unit test on fixture / aggregate on Silver | 50 failures with `NULL_EMAIL` |
| Duplicate customer_id | Unit test | 10+ rows flagged `DUPLICATE_CUSTOMER_ID` |
| NULL customer_id on orders | Unit test | 100 failures |
| NULL product_id | Unit test | 200 failures |
| Orphan customer_id | Unit test | 50 failures `RI_CUSTOMER_NOT_FOUND` |
| Orphan product_id | Unit test | 30 failures |
| Duplicate order_id | Unit test | 20+ rows flagged |
| Pass rate reported | Integration / DQ table query | `fail_pct > 0` for affected rules |
| Gold exclusion | Unit test on aggregation | Invalid orders not counted in `total_revenue` |
| Business logic | Unit test per BL rule | Correct flag when condition injected in fixture |

**Fixture strategy:** `tests/fixtures/csv/` with one row per failure type plus valid rows.

---

## Data Quality Reporting Deliverables

| Artefact | Location (planned) |
|----------|-------------------|
| DQ summary table | `dq.dq_validation_summary` |
| DQ reporting notebook/query | `notebooks/` or `src/.../quality/reporting.py` |
| Strategy doc | This file |
| Evidence in README | Expected vs actual fail counts after pipeline run |
