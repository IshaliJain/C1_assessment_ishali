# Design Notes

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│  Source: customers.csv | orders.csv | products.csv              │
│  Location: repo data/ → DBFS or Unity Catalog volume (runtime)  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  BRONZE (raw landing)                                           │
│  bronze_customers | bronze_orders | bronze_products             │
│  + ingestion_timestamp, source_file, row-level raw values       │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  SILVER (validated + flagged)                                   │
│  silver_customers | silver_orders | silver_products             │
│  + is_valid, dq_failure_reasons, validation_timestamp           │
│  DQ metrics tables → dq schema                                  │
│  Business logic → 05_quality_business_logic.py                  │
└────────────────────────────┬────────────────────────────────────┘
                             │ valid records only
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  GOLD (business aggregations)                                   │
│  gold_sales_by_product                                          │
│  gold_revenue_by_customer                                       │
│  gold_customer_segmentation                                     │
│  + 03_daily_weekly_trends.sql (supplementary)                   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  Databricks SQL Dashboard (3+ visualizations)                   │
└─────────────────────────────────────────────────────────────────┘
```

**Technology stack (in scope):** Databricks, PySpark/Python, SQL, Delta Lake, CSV, Databricks SQL Dashboard.

**Explicitly out of scope:** Streaming, ML, REST APIs, Airflow/Dagster/other orchestration frameworks.

## Source-to-Bronze Flow

1. **Generate or locate CSVs** — Sample data generator (deterministic seed) writes `customers.csv`, `orders.csv`, `products.csv` with intentional DQ defects.
2. **Upload to runtime path** — Files placed on DBFS or Unity Catalog volume (config-driven).
3. **Bronze ingestion notebook/job** — Reads each CSV with Spark; writes Delta tables under `bronze` schema.
4. **Metadata capture** — Append technical columns: `ingestion_timestamp`, `source_file_name` (and optionally `ingestion_batch_id`).
5. **Logging** — Log per-table row count read vs written; fail on missing file or zero-byte input.

```
CSV → spark.read → (+ metadata columns) → Delta bronze_* (overwrite per run)
```

## Bronze Design

| Aspect | Design decision |
|--------|-----------------|
| Purpose | Immutable-style raw landing zone |
| Transformations | **None** business cleansing; no joins; no deduplication |
| Typing | Explicit schema from data model; parse dates/decimals at read time only as type coercion for Delta storage — raw string column optional if strict raw preservation needed |
| Storage | Delta Lake tables in `bronze` schema |
| Tables | `bronze_customers`, `bronze_orders`, `bronze_products` |
| Load mode | Overwrite per assessment run (assumption — see requirements ambiguities) |
| Error handling | Missing path → raise/log fatal error; schema mismatch → log and fail |

**Bronze column rule:** All source columns preserved with original semantics. Technical metadata only.

## Silver Design

Silver applies **validation, flagging, and metrics** — not silent removal.

### Validation modules

| Module | Responsibility |
|--------|----------------|
| `04_silver_validate.py` (or equivalent) | Completeness, uniqueness, RI, type checks |
| `05_quality_business_logic.py` | Business rules (amount consistency, date logic, status/payment) |

### Output pattern

Each Silver entity table includes:

| Column | Purpose |
|--------|---------|
| All source columns | Preserved values |
| `is_valid` | `TRUE` if record passes all applicable rules |
| `dq_failure_reasons` | Comma-separated or array of rule codes (e.g. `NULL_EMAIL`, `DUPLICATE_ORDER_ID`, `RI_CUSTOMER_MISSING`) |
| `validation_timestamp` | When validation ran |

**Valid vs invalid routing:**
- Gold reads `WHERE is_valid = TRUE` (and entity-appropriate filters).
- Invalid records remain queryable in Silver for audit and DQ reporting.
- Assessment requirement: do not silently delete.

### Referential integrity

- **Orders → Customers:** `customer_id` must exist in `silver_customers` where `customer_id` is not null (check against valid customer IDs or bronze customer IDs — working decision: check against **bronze/customers distinct customer_id** to detect orphan FKs even when customer row itself is invalid).
- **Orders → Products:** Same pattern for `product_id`.

> **Note:** RI check target (bronze vs silver-valid only) is an assumption documented in requirements-analysis.md.

### Data quality metrics

Per validation run, write to `dq` schema (e.g. `dq_validation_summary`):

- `table_name`, `rule_name`, `total_rows`, `failed_rows`, `passed_rows`, `pass_pct`, `fail_pct`, `run_timestamp`

## Gold Design

Gold contains **business-ready aggregations** built from valid Silver data.

### Required outputs

| Table / artefact | Grain | Key metrics |
|------------------|-------|-------------|
| `gold_sales_by_product` | One row per product | `total_orders`, `total_revenue`, `avg_order_value` |
| `gold_revenue_by_customer` | One row per customer | `total_orders`, `total_revenue`, `avg_order_value`, `lifetime_value_actual` |
| `gold_customer_segmentation` | One row per segment | `customer_count`, `avg_revenue`, `total_revenue` |

### Supplementary: `03_daily_weekly_trends.sql`

- **Purpose:** Daily and weekly revenue (and/or order count) trends for dashboard time-series or supplementary analysis.
- **Does not replace** the three required Gold tables.
- **Suggested outputs:** `gold_daily_trends`, `gold_weekly_trends` or a single trends view with `period_type` column.
- **Source:** Valid Silver orders joined to products/customers as needed.

### Aggregation rules (working decisions)

| Metric | Definition |
|--------|------------|
| `total_orders` | COUNT of valid orders |
| `total_revenue` | SUM of `total_amount` on valid orders |
| `avg_order_value` | `total_revenue / total_orders` (NULL-safe) |
| `lifetime_value_actual` | Per-customer SUM of valid order `total_amount` |
| Customer segmentation `avg_revenue` | `total_revenue / customer_count` per segment |

## Dashboard Design

| # | Visualization | Type | Primary source |
|---|---------------|------|----------------|
| 1 | Top 10 products by revenue | Bar chart | `gold_sales_by_product` |
| 2 | Customer revenue distribution | Histogram | `gold_revenue_by_customer` |
| 3 | Customer segmentation | Pie chart | `gold_customer_segmentation` |

**Deliverables:**
- SQL query files under `src/dashboard/dashboard_queries.sql`
- `src/dashboard/DASHBOARD_GUIDE.md` — workspace, warehouse, dataset binding, chart setup

Optional 4th visualization (e.g. daily trend line chart from `03_daily_weekly_trends.sql`) satisfies "3+" requirement without conflicting with mandatory three.

## Error Handling Approach

| Layer | Error type | Handling |
|-------|------------|----------|
| Ingestion | Missing CSV / path | Log error; raise exception; halt pipeline |
| Ingestion | Empty file | Log warning/error; configurable fail |
| Bronze | Schema mismatch | Fail with descriptive message listing column delta |
| Silver | Unexpected null in non-nullable type column | Flag in `dq_failure_reasons`; continue processing |
| Silver | Rule execution failure | Log rule name and exception; fail run if infrastructure error |
| Gold | No valid orders | Produce empty Gold tables with correct schema; log warning |
| All | Config missing | `validate_config` script fails fast before run |

**Logging:** Python `logging` module with consistent format: timestamp, layer, table, message.

## Testing Approach

| Tier | Scope | Tooling |
|------|-------|---------|
| **Unit (required minimum)** | DQ rule functions, metric calculations, config loading | `pytest` + small CSV fixtures |
| **Integration (optional)** | End-to-end on sample data in Databricks | Notebook smoke test |

**Test fixtures:** Minimal deterministic CSVs in `tests/fixtures/csv/` covering one failure per rule type.

**Validation tests:**
- Assert intentional NULL email count = 50 in Silver failures
- Assert duplicate `order_id` count = 20 flagged
- Assert Gold excludes invalid orders

## Debugging Approach

Document in `debugging-notes.md`:

1. **Symptom → layer → query** — e.g. "Gold revenue too high" → check Silver `is_valid` filter
2. **DQ drill-down** — Query `dq_validation_summary` and `silver_* WHERE is_valid = FALSE`
3. **Bronze comparison** — Compare raw Bronze vs source CSV row counts
4. **Spark UI** — For Databricks runtime performance issues (informational only)

## Maintainability Considerations

| Practice | Implementation |
|----------|----------------|
| Config-driven names | `config/pipeline_config.yaml` |
| DQ rules as data | `config/data_quality_rules.yaml` where practical |
| Thin notebooks | Notebooks call `src/medallion_pipeline/*` modules |
| SQL versioned | DDL and dashboard SQL in repo, not only in UI |
| Single spec reference | `cursor-workflow/spec.md` for all implementation prompts |
| Phased git commits | One layer or concern per commit message |

## Repository Layout (target)

Aligns with `cursor-workflow/task-breakdown.md`:

```
data/
database/
src/
  data_generation/
  bronze/
  silver/
  gold/
  dashboard/
tests/
ai-prompts/
cursor-workflow/
```
