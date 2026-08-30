# Project Context

> Persistent context for Cursor-assisted development.  
> Canonical specification: `cursor-workflow/spec.md`

## 1. Project Objective

Build a batch Databricks Medallion pipeline for e-commerce sales data: CSV → Bronze (raw) → Silver (validated/flagged) → Gold (aggregations) → SQL Dashboard. Demonstrate production-quality engineering and traceable AI-assisted workflow for an internal capability assessment.

## 2. Business Context

An e-commerce company ingests daily sales data from three sources: customer database, order system, and product catalog. The pipeline must handle intentional data quality issues and produce business-ready analytics.

## 3. Technology Stack

- Databricks
- PySpark / Python
- SQL
- Delta Lake
- CSV source files (S3/DBFS at runtime)
- Databricks SQL Dashboard

## 4. Medallion Architecture

```
CSV → Bronze (raw) → Silver (validate + flag) → Gold (aggregations) → Dashboard
```

- **Bronze:** Raw ingestion only; no business transforms
- **Silver:** DQ validation; flag bad records; do not silently delete
- **Gold:** Business-ready aggregations from valid Silver data

## 5. Source Datasets

| File | ~Rows | Key |
|------|-------|-----|
| `customers.csv` | 10,000 | `customer_id` PK |
| `orders.csv` | 100,000 | `order_id` PK; FKs to customers, products |
| `products.csv` | 500 | `product_id` PK |

See `data-model.md` for full schemas.

## 6. Data Quality Requirements

Silver must implement:

1. **Completeness** — `email`, `customer_id`, `product_id` (entity-appropriate)
2. **Uniqueness** — duplicate `order_id`, `customer_id`
3. **Referential integrity** — orders FKs to customers and products
4. **Type validation**
5. **Business logic** — `src/silver/05_quality_business_logic.py`

Bad records: flag with `is_valid` + `dq_failure_reasons`; report pass/fail percentages.

See `data-quality-strategy.md` for rule catalogue.

## 7. Gold Requirements

Three required aggregations:

1. **Sales by Product** — product_id, product_name, category, total_orders, total_revenue, avg_order_value
2. **Revenue by Customer** — customer_id, customer_name, customer_segment, total_orders, total_revenue, avg_order_value, lifetime_value_actual
3. **Customer Segmentation** — segment_type, customer_count, avg_revenue, total_revenue

Supplementary: `src/gold/03_daily_weekly_trends.sql` (does not replace the three above).

## 8. Dashboard Requirements

3+ Databricks SQL visualizations:

1. Top 10 products by revenue (bar chart)
2. Customer revenue distribution (histogram)
3. Customer segmentation (pie chart)

Plus dashboard SQL queries and configuration guide.

## 9. Testing Expectations

- At least one meaningful test tier (unit tests planned)
- Deterministic fixtures matching intentional DQ counts
- Tests runnable via pytest

## 10. Documentation Expectations

Required artefacts: requirements analysis, design notes, data model, DQ strategy, debugging notes, reflection, AI prompt history, final AI usage summary, Cursor workflow documentation, README.

## 11. Engineering Principles

- Bronze raw; no business transforms in Bronze
- Silver flags bad data; never silently deletes
- Config/constants over hardcoded values
- Deterministic, reproducible data generation (fixed seed)
- Modular, testable, readable code
- Validate AI-generated code before accepting
- Document rejected or modified AI suggestions
- No scope creep

## 12. Explicit Out of Scope

- Streaming
- ML / feature engineering
- REST APIs
- Orchestration frameworks (Airflow, Dagster, etc.)
- Silent deletion of bad records
- Requirements not in `cursor-workflow/spec.md`

## Related Documents

| Document | Path |
|----------|------|
| Canonical spec | `cursor-workflow/spec.md` |
| Requirements | `requirements-analysis.md` |
| Design | `design-notes.md` |
| Data model | `data-model.md` |
| DQ strategy | `data-quality-strategy.md` |
| Task breakdown | `cursor-workflow/task-breakdown.md` |
| Cursor rules | `cursor-workflow/cursor-rules-or-instructions.md` |
