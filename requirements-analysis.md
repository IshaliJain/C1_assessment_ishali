# Requirements Analysis

## Problem Statement

An e-commerce company needs a batch data pipeline on Databricks that ingests daily sales data from three operational sources (customers, orders, products), lands raw data in a Bronze layer, validates and flags data quality issues in Silver, produces business-ready aggregations in Gold, and exposes insights through a Databricks SQL Dashboard.

The pipeline must demonstrate Medallion Architecture principles (Bronze → Silver → Gold), intentional data quality handling, reproducible sample data generation, and production-oriented engineering practices suitable for an internal capability assessment.

## Functional Requirements

### FR-1: Source Data

| ID | Requirement | Source |
|----|-------------|--------|
| FR-1.1 | Ingest three CSV files: `customers.csv`, `orders.csv`, `products.csv` | Assessment |
| FR-1.2 | Source files are read from S3/DBFS (or equivalent Databricks-accessible storage) | Assessment |
| FR-1.3 | `customers.csv` contains ~10,000 rows with defined schema | Assessment |
| FR-1.4 | `orders.csv` contains ~100,000 rows with defined schema | Assessment |
| FR-1.5 | `products.csv` contains ~500 rows with defined schema | Assessment |
| FR-1.6 | Sample data generator produces the three CSV files with intentional data quality issues | Assessment |
| FR-1.7 | Three seed/sample CSV files are included in the repository | Assessment |

### FR-2: Intentional Data Quality Issues

| Dataset | Issue | Count |
|---------|-------|-------|
| customers | NULL `email` | 50 |
| customers | duplicate `customer_id` | 10 |
| orders | NULL `customer_id` | 100 |
| orders | NULL `product_id` | 200 |
| orders | `customer_id` not in customers | 50 |
| orders | `product_id` not in products | 30 |
| orders | duplicate `order_id` | 20 |
| **Total (orders context)** | ~700 problematic rows out of ~100,000 orders | Assessment |

### FR-3: Bronze Layer

| ID | Requirement | Source |
|----|-------------|--------|
| FR-3.1 | Ingest all three CSV files into Bronze tables | Assessment |
| FR-3.2 | Preserve raw source data without business transformations or cleaning | Assessment |
| FR-3.3 | Handle schema inference and data types | Assessment |
| FR-3.4 | Log ingestion metadata (row counts, ingestion timestamp) | Assessment |

### FR-4: Silver Layer

| ID | Requirement | Source |
|----|-------------|--------|
| FR-4.1 | **Completeness:** No NULLs in critical fields including `email`, `customer_id`, and `product_id` | Assessment |
| FR-4.2 | **Uniqueness:** Detect duplicate `order_id` and `customer_id` records | Assessment |
| FR-4.3 | **Referential integrity:** Validate `customer_id` against customers; validate `product_id` against products | Assessment |
| FR-4.4 | **Type validation:** Validate expected data types and parse/validation behaviour | Assessment |
| FR-4.5 | Implement business-logic validation (repository includes `05_quality_business_logic.py`) | Assessment |
| FR-4.6 | Do not silently delete bad records | Assessment |
| FR-4.7 | Flag bad records with an appropriate quality result/reason field | Assessment |
| FR-4.8 | Generate data quality metrics showing pass/fail percentages | Assessment |

### FR-5: Gold Layer

| ID | Requirement | Source |
|----|-------------|--------|
| FR-5.1 | **Sales by Product:** `product_id`, `product_name`, `category`, `total_orders`, `total_revenue`, `avg_order_value` | Assessment |
| FR-5.2 | **Revenue by Customer:** `customer_id`, `customer_name`, `customer_segment`, `total_orders`, `total_revenue`, `avg_order_value`, `lifetime_value_actual` | Assessment |
| FR-5.3 | **Customer Segmentation:** `segment_type`, `customer_count`, `avg_revenue`, `total_revenue` | Assessment |
| FR-5.4 | Repository includes `03_daily_weekly_trends.sql` — supplementary trend analysis (see design notes) | Assessment |

### FR-6: Dashboard

| ID | Requirement | Source |
|----|-------------|--------|
| FR-6.1 | Create 3+ Databricks SQL dashboard visualizations | Assessment |
| FR-6.2 | Top 10 products by revenue — bar chart | Assessment |
| FR-6.3 | Customer revenue distribution — histogram | Assessment |
| FR-6.4 | Customer segmentation — pie chart | Assessment |
| FR-6.5 | Provide dashboard SQL queries and a dashboard configuration guide | Assessment |

### FR-7: Platform and Repository Deliverables

| ID | Requirement | Source |
|----|-------------|--------|
| FR-7.1 | Database/schema setup | Assessment |
| FR-7.2 | Input validation and error handling | Assessment |
| FR-7.3 | Data quality reporting | Assessment |
| FR-7.4 | At least one meaningful test tier | Assessment |
| FR-7.5 | README with end-to-end setup instructions | Assessment |
| FR-7.6 | Full AI prompt history | Assessment |
| FR-7.7 | Requirement analysis | Assessment |
| FR-7.8 | Design documentation | Assessment |
| FR-7.9 | Data model documentation | Assessment |
| FR-7.10 | Data quality strategy documentation | Assessment |
| FR-7.11 | Debugging notes | Assessment |
| FR-7.12 | Reflection | Assessment |
| FR-7.13 | Final AI usage summary | Assessment |
| FR-7.14 | Cursor workflow documentation | Assessment |

### FR-8: Cursor / AI-Assisted Workflow Evidence

| ID | Requirement | Source |
|----|-------------|--------|
| FR-8.1 | Persistent project context | Assessment |
| FR-8.2 | Specification referenced repeatedly during development | Assessment |
| FR-8.3 | Cursor rules/instructions | Assessment |
| FR-8.4 | Explicit task breakdown | Assessment |
| FR-8.5 | Multiple iterations | Assessment |
| FR-8.6 | Validation before accepting generated code | Assessment |
| FR-8.7 | Rejection/correction of unsuitable AI suggestions | Assessment |
| FR-8.8 | Git commits showing meaningful development phases | Assessment |

## Non-Functional Requirements

| ID | Requirement | Rationale |
|----|-------------|-----------|
| NFR-1 | **Reproducibility:** Sample data generation must be deterministic (fixed seed) | Assessment principle; supports testing |
| NFR-2 | **Modularity:** Pipeline logic separated from notebook orchestration | Maintainability; testability |
| NFR-3 | **Configuration over hardcoding:** Catalog, schema, paths, and table names externalised | Maintainability |
| NFR-4 | **Traceability:** Bronze retains raw values; Silver records why records failed | Assessment Silver behaviour |
| NFR-5 | **Observability:** Structured logging and ingestion/DQ metrics | Error handling and DQ reporting requirements |
| NFR-6 | **Appropriate scope:** No streaming, ML, APIs, or orchestration frameworks unless explicitly required | User / assessment constraint |
| NFR-7 | **Assessment evidence:** Documentation and AI workflow artefacts are first-class deliverables | Assessment mandatory requirements |

## Assumptions

> Assumptions are working decisions where the assessment is silent. See [Assessment Ambiguities and Working Decisions](#assessment-ambiguities-and-working-decisions) for full detail.

| ID | Assumption |
|----|------------|
| A-1 | Unity Catalog (or equivalent catalog.schema.table naming) is used for database/schema setup |
| A-2 | Bronze tables are named `bronze_customers`, `bronze_orders`, `bronze_products` (or equivalent per config) |
| A-3 | Silver produces validated views/tables plus quarantine/flagged outputs — bad records are excluded from Gold inputs but retained in Silver |
| A-4 | Gold aggregations use **valid Silver orders only** (records passing all order-level DQ checks) |
| A-5 | `total_revenue` and `avg_order_value` in Gold are computed from order `total_amount` on valid orders |
| A-6 | `lifetime_value_actual` in Gold is the **computed** sum of valid order revenue per customer, distinct from source `lifetime_value` |
| A-7 | `03_daily_weekly_trends.sql` supports supplementary trend reporting and does not replace the three required Gold aggregation outputs |
| A-8 | Business-logic rules in `05_quality_business_logic.py` are limited to rules inferable from the order/customer/product schemas (documented in data-quality-strategy.md) |
| A-9 | Local development uses committed sample CSV subsets; full ~10k/100k/500 datasets are generated in Databricks or via the data generator script |
| A-10 | Pass/fail percentages are calculated as `(valid_rows / total_rows) * 100` per table and per rule, with no fixed numeric pass threshold beyond demonstrating intentional failures |

## Edge Cases

| ID | Edge Case | Expected Handling |
|----|-----------|-------------------|
| EC-1 | Duplicate `customer_id` in customers — multiple rows with same PK | Flag all duplicates in Silver; none treated as canonical without explicit dedup rule |
| EC-2 | Duplicate `order_id` in orders | Flag duplicates in Silver; exclude from Gold aggregations |
| EC-3 | Order references missing `customer_id` or `product_id` | Referential integrity failure; flag with reason |
| EC-4 | Order with valid FKs but NULL `email` on linked customer | Customer-level completeness failure affects customer Silver/Gold; order may still be valid at order grain if only order fields are checked |
| EC-5 | `payment_date` is NULL (allowed by schema) | Not listed as intentional DQ issue; nullable field accepted unless business rule states otherwise |
| EC-6 | `order_status` = Cancelled with non-null `payment_date` | Potential business-logic flag (see data-quality-strategy.md — proposed rule) |
| EC-7 | `total_amount` ≠ `quantity * unit_price` | Potential business-logic flag (proposed rule) |
| EC-8 | Empty CSV or missing source file | Fail ingestion with explicit error; do not create empty Gold outputs silently |
| EC-9 | Re-run of pipeline on same data | Idempotent or append-with-batch metadata — working decision required (see ambiguities) |
| EC-10 | Customer with no valid orders | Appears in customer tables with zero orders/revenue where applicable |

## Clarifications / Ambiguities

See [Assessment Ambiguities and Working Decisions](#assessment-ambiguities-and-working-decisions) below and `cursor-workflow/spec.md` for the canonical list.

## Acceptance Criteria

### Bronze

- [ ] All three CSV files are ingested into Bronze Delta tables
- [ ] Bronze data matches source CSV values (no cleansing transformations)
- [ ] Ingestion metadata columns are present (`ingestion_timestamp` at minimum; row counts logged)
- [ ] Schema inference / explicit typing is applied and documented

### Silver

- [ ] Completeness, uniqueness, referential integrity, and type validation are implemented
- [ ] Business-logic validation is implemented in `05_quality_business_logic.py`
- [ ] Bad records are flagged, not silently deleted
- [ ] Quality result/reason field is populated for failed records
- [ ] DQ metrics with pass/fail percentages are produced

### Gold

- [ ] `gold_sales_by_product` (or equivalent) matches required columns
- [ ] `gold_revenue_by_customer` (or equivalent) matches required columns including `lifetime_value_actual`
- [ ] `gold_customer_segmentation` (or equivalent) matches required columns
- [ ] `03_daily_weekly_trends.sql` exists and is integrated per design (supplementary)

### Dashboard

- [ ] 3+ visualizations created in Databricks SQL Dashboard
- [ ] Bar chart: Top 10 products by revenue
- [ ] Histogram: Customer revenue distribution
- [ ] Pie chart: Customer segmentation
- [ ] Dashboard SQL queries and configuration guide are in the repository

### Repository and Engineering

- [ ] Sample data generator with intentional DQ issues (~specified counts)
- [ ] Three sample/seed CSV files in repository
- [ ] Database/schema setup scripts/notebooks
- [ ] Input validation and error handling demonstrated
- [ ] Data quality reporting artefact(s)
- [ ] At least one meaningful test tier with passing tests
- [ ] README with end-to-end setup instructions

### Documentation and AI Workflow

- [ ] Requirement analysis (this document)
- [ ] Design documentation
- [ ] Data model
- [ ] Data quality strategy
- [ ] Debugging notes
- [ ] Reflection
- [ ] Full AI prompt history
- [ ] Final AI usage summary
- [ ] Cursor workflow documentation
- [ ] Git history shows phased commits

---

## Assessment Ambiguities and Working Decisions

| # | What the assessment says | What is unclear | Working decision | Label |
|---|--------------------------|-----------------|------------------|-------|
| 1 | CSV/S3/DBFS as source | Whether local repo CSVs, DBFS paths, or S3 buckets are primary; whether all three must be supported | Use repo `data/` CSVs for generation and local tests; configure a single Databricks path (DBFS or Unity Catalog volume) for runtime ingestion. Document path in README/config. | **Assumption** |
| 2 | "Database/schema setup" | Unity Catalog vs Hive metastore; exact catalog/schema names | Use Unity Catalog pattern: one catalog, schemas `bronze`, `silver`, `gold`, `dq` (DQ metrics). Names in `config/`. | **Assumption** |
| 3 | Bronze: "schema inference and data types" | Whether inference is automatic or explicit schema is required | Apply explicit schema matching source spec; use inference only as fallback with logged warnings. | **Assumption** |
| 4 | Silver completeness: "email, customer_id and product_id" | `email` is on customers, not orders; whether customer email NULL invalidates orders | **Customers:** flag rows with NULL `email`. **Orders:** flag NULL `customer_id` and `product_id`. Order RI checks cover orphan FKs. Customer email NULL does not automatically invalidate unrelated order rows unless joined validation is required. | **Assumption** |
| 5 | Silver uniqueness: duplicate `customer_id` and `order_id` | Which duplicate row is "valid" if any | Flag **all** rows participating in a duplicate key group as `DUPLICATE_*` failures. No silent deduplication. | **Assumption** (consistent with "do not silently delete") |
| 6 | Silver bad-record storage pattern | Single table with flag vs separate quarantine tables | Silver valid tables (`silver_*`) contain only passing records; `silver_*_quarantine` (or `is_valid` + `dq_failure_reasons` on unified table) retains failures. Prefer unified table with `is_valid` BOOLEAN and `dq_failure_reasons` STRING for auditability. | **Assumption** |
| 7 | `05_quality_business_logic.py` | Specific business rules not listed | Implement minimal schema-derived rules: (a) `total_amount = quantity * unit_price` within tolerance; (b) `payment_date >= order_date` when `payment_date` IS NOT NULL; (c) `Completed` orders should have `payment_date` NOT NULL. Document as proposed rules in data-quality-strategy.md. | **Assumption** |
| 8 | Gold `lifetime_value_actual` | Definition not given; source has `lifetime_value` | `lifetime_value_actual` = SUM of valid order `total_amount` per customer. Source `lifetime_value` retained in Silver for comparison only. | **Assumption** |
| 9 | Gold `total_revenue`, `avg_order_value` | Whether cancelled/pending orders count; revenue formula | Include all **valid Silver orders** regardless of status unless business rule excludes Cancelled. `avg_order_value = total_revenue / total_orders`. Document if Cancelled are excluded after review. | **Assumption** |
| 10 | `03_daily_weekly_trends.sql` | Whether this is a fourth Gold table or dashboard-only SQL | Implement as supplementary SQL artefact producing daily/weekly revenue (and/or order) trends from valid orders. Does not replace the three named Gold aggregations. | **Assumption** |
| 11 | DQ pass/fail thresholds | Numeric thresholds not specified | Report actual pass/fail percentages; no arbitrary "95% pass" gate. Intentional issues should produce measurable fail rates. | **Assumption** |
| 12 | "~10,000 customers" with 10 duplicate IDs | Exact row count after generation | Generator produces 10,000 rows including 10 duplicate `customer_id` values (net 9,990 unique IDs). | **Assumption** |
| 13 | "~700 problematic rows" in orders | Whether customer duplicate issues count toward 700 | 700 refers to order-level issues: 100+200+50+30+20 = 400 explicit order DQ rows minimum; remaining gap may include overlap or customer issues counted separately. Generator should target documented per-rule counts. | **Assumption** |
| 14 | "At least one meaningful test tier" | Unit vs integration vs Databricks-only | Provide **unit tests** for DQ rule functions and Gold aggregation logic using small fixtures; optional smoke notebook test documented separately. | **Assumption** |
| 15 | Bronze re-run / idempotency | Overwrite vs append not specified | Bronze uses **overwrite** per table per pipeline run for assessment simplicity; ingestion metadata captures `ingestion_timestamp`. | **Assumption** |
| 16 | Dashboard histogram binning | Bin strategy not specified | Use SQL `WIDTH_BUCKET` or equivalent with documented bin count (e.g. 10 bins) over customer `total_revenue` from Gold. | **Assumption** |
| 17 | Type validation scope | Which columns and failure behaviour | Validate all source columns against data-model types; unparseable values flagged in Silver with `TYPE_VALIDATION_*` reason. | **Assumption** (extends assessment type validation requirement) |
| 18 | Customer segmentation `segment_type` | Mapping from `customer_segment` | `segment_type` maps directly from source `customer_segment` values: Premium, Standard, Basic. | **Directly supported** (column values given in source spec) |

---

## Definition of Done — Concise Checklist

Use this for final sign-off before submission.

**Data & Pipeline**
- [ ] Generator produces 3 CSVs with exact intentional DQ issue counts
- [ ] Bronze: 3 raw tables, metadata logged
- [ ] Silver: 4 validation categories + business logic; flagged quarantine; DQ metrics
- [ ] Gold: 3 required aggregation outputs + trends SQL
- [ ] Dashboard: 3 required charts + queries + setup guide

**Quality & Tests**
- [ ] Error handling on missing/invalid inputs
- [ ] DQ report shows expected fail rates for intentional issues
- [ ] Tests pass (unit tier minimum)

**Docs & AI Evidence**
- [ ] All mandatory docs complete
- [ ] Prompt history, debugging notes, reflection, AI summary present
- [ ] Cursor workflow documented; phased git history visible

**Review**
- [ ] No scope creep (streaming, ML, APIs, extra frameworks)
- [ ] Bronze has no business transforms
- [ ] Silver does not silently delete bad records
- [ ] Assumptions documented and reviewed
