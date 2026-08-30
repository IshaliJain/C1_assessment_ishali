# Canonical Technical Specification

> **Status:** Approved for implementation reference  
> **Version:** 1.0  
> **Last updated:** 2026-08-30  
> **Use:** Reference this document in all Cursor implementation prompts.

---

## 1. Project Objective

Build an AI-assisted Databricks Medallion Architecture pipeline for e-commerce sales data that:

1. Ingests three CSV sources into Bronze (raw)
2. Validates and flags data quality issues in Silver
3. Produces three required Gold business aggregations
4. Powers a Databricks SQL Dashboard with 3+ visualizations
5. Demonstrates production-quality engineering and traceable Cursor-assisted development

---

## 2. Scope

### In scope

- Batch CSV ingestion (S3/DBFS)
- Delta Lake Bronze, Silver, Gold tables
- PySpark / Python pipeline modules
- SQL (DDL, Gold, dashboard, `03_daily_weekly_trends.sql`)
- Deterministic sample data generator with intentional DQ issues
- Data quality validation, flagging, and metrics
- Databricks SQL Dashboard
- Unit tests (minimum one meaningful tier)
- Full documentation and AI workflow artefacts

### Out of scope (explicit)

| Item | Reason |
|------|--------|
| Streaming / Structured Streaming | Not in assessment |
| ML / feature engineering | Not in assessment |
| REST APIs / microservices | Not in assessment |
| Airflow, Dagster, ADF, other orchestrators | Not in assessment |
| Real-time ingestion | Not in assessment |
| Additional source systems beyond 3 CSVs | Not in assessment |
| Silent deletion of bad records | Contradicts assessment |

---

## 3. Architecture

```
CSV (S3/DBFS) → Bronze (raw Delta) → Silver (validated + flagged) → Gold (aggregations) → SQL Dashboard
```

**Schemas (assumption):** `{catalog}.bronze`, `{catalog}.silver`, `{catalog}.gold`, `{catalog}.dq`

**Key modules (planned):**

| Artefact | Purpose |
|----------|---------|
| `database/schema.sql` | Database/schema setup |
| `src/data_generation/generate_sample_data.py` | Sample data generator |
| `src/bronze/` | Bronze ingestion |
| `src/silver/` | Silver DQ validation |
| `src/gold/` | Gold aggregations |
| `src/silver/05_quality_business_logic.py` | Business-logic validation |
| `src/gold/03_daily_weekly_trends.sql` | Supplementary trend SQL |
| `src/dashboard/dashboard_queries.sql` | Dashboard SQL |

---

## 4. Source Schemas

### customers.csv (~10,000 rows)

| Column | Type | PK/FK |
|--------|------|-------|
| customer_id | INT | PK |
| customer_name | STRING | |
| email | STRING | |
| country | STRING | |
| signup_date | DATE | |
| customer_segment | STRING | Premium / Standard / Basic |
| lifetime_value | DECIMAL | |

### orders.csv (~100,000 rows)

| Column | Type | PK/FK |
|--------|------|-------|
| order_id | INT | PK |
| customer_id | INT | FK → customers |
| order_date | DATE | |
| product_id | INT | FK → products |
| quantity | INT | |
| unit_price | DECIMAL | |
| total_amount | DECIMAL | |
| order_status | STRING | Pending / Completed / Cancelled |
| payment_date | DATE | nullable |

### products.csv (~500 rows)

| Column | Type | PK/FK |
|--------|------|-------|
| product_id | INT | PK |
| product_name | STRING | |
| category | STRING | |
| price | DECIMAL | |
| cost | DECIMAL | |
| stock_quantity | INT | |
| reorder_level | INT | |

### Intentional DQ issues

| Dataset | Issue | Count |
|---------|-------|-------|
| customers | NULL email | 50 |
| customers | duplicate customer_id | 10 |
| orders | NULL customer_id | 100 |
| orders | NULL product_id | 200 |
| orders | customer_id not in customers | 50 |
| orders | product_id not in products | 30 |
| orders | duplicate order_id | 20 |

---

## 5. Quality Requirements

### Categories (assessment-required)

1. **Completeness** — No NULLs in `email`, `customer_id`, `product_id` (entity-appropriate)
2. **Uniqueness** — Duplicate `order_id`, `customer_id`
3. **Referential integrity** — orders FKs to customers and products
4. **Type validation** — Expected types and parse behaviour
5. **Business logic** — `05_quality_business_logic.py`

### Silver behaviour (mandatory)

- Do **not** silently delete bad records
- Flag with `is_valid` + `dq_failure_reasons` (or equivalent)
- Generate pass/fail percentage metrics

### Proposed business-logic rules (assumption — see data-quality-strategy.md)

- BL-01: `total_amount ≈ quantity * unit_price`
- BL-02: `payment_date >= order_date` when payment_date present
- BL-03: Completed orders require payment_date

---

## 6. Bronze Requirements

| # | Requirement |
|---|-------------|
| B-1 | Ingest all 3 CSVs from S3/DBFS |
| B-2 | Create Bronze Delta tables |
| B-3 | Preserve raw data — no business transforms or cleaning |
| B-4 | Schema inference / explicit data types |
| B-5 | Log ingestion metadata: row counts, ingestion_timestamp |

**Allowed additions:** `ingestion_timestamp`, `source_file_name` only.

---

## 7. Silver Requirements

| # | Requirement |
|---|-------------|
| S-1 | Implement completeness, uniqueness, RI, type validation |
| S-2 | Implement `05_quality_business_logic.py` |
| S-3 | Flag invalid records; retain in Silver |
| S-4 | Populate quality reason field |
| S-5 | Output DQ metrics with pass/fail % |

**Gold input rule:** `is_valid = TRUE` only.

---

## 8. Gold Requirements

### Required aggregations (assessment)

**8.1 Sales by Product**

| Column |
|--------|
| product_id, product_name, category, total_orders, total_revenue, avg_order_value |

**8.2 Revenue by Customer**

| Column |
|--------|
| customer_id, customer_name, customer_segment, total_orders, total_revenue, avg_order_value, lifetime_value_actual |

**8.3 Customer Segmentation**

| Column |
|--------|
| segment_type, customer_count, avg_revenue, total_revenue |

### Supplementary (assessment artefact)

**8.4 `03_daily_weekly_trends.sql`** — Daily/weekly trend metrics from valid orders. Does not replace 8.1–8.3.

### Metric definitions (assumption)

| Metric | Definition |
|--------|------------|
| total_orders | COUNT valid orders |
| total_revenue | SUM total_amount |
| avg_order_value | total_revenue / total_orders |
| lifetime_value_actual | SUM total_amount per customer (computed, not source lifetime_value) |
| segment_type | Maps from customer_segment |

---

## 9. Dashboard Requirements

| # | Visualization | Chart type | Source |
|---|---------------|------------|--------|
| D-1 | Top 10 products by revenue | Bar | gold_sales_by_product |
| D-2 | Customer revenue distribution | Histogram | gold_revenue_by_customer |
| D-3 | Customer segmentation | Pie | gold_customer_segmentation |

**Also required:**
- Dashboard SQL queries (versioned in repo)
- Dashboard configuration guide

Minimum 3 visualizations (assessment: "3+").

---

## 10. Testing Requirements

| # | Requirement |
|---|-------------|
| T-1 | At least one meaningful test tier |
| T-2 | Unit tests for DQ rules and Gold logic (assumption) |
| T-3 | Deterministic fixtures matching intentional DQ counts |
| T-4 | Tests runnable locally via pytest |

---

## 11. Documentation Requirements

| Document | Path |
|----------|------|
| Requirements analysis | `requirements-analysis.md` |
| Design notes | `design-notes.md` |
| Data model | `data-model.md` |
| Data quality strategy | `data-quality-strategy.md` |
| This spec | `cursor-workflow/spec.md` |
| Task breakdown | `cursor-workflow/task-breakdown.md` |
| Project context | `cursor-workflow/project-context.md` |
| Cursor rules | `cursor-workflow/cursor-rules-or-instructions.md` |
| README | `README.md` |
| AI prompt history | `ai-prompts/` |
| Debugging notes | `debugging-notes.md` |
| Reflection | `reflection.md` |
| Final AI usage summary | `final-ai-usage-summary.md` |
| Tool workflow | `tool-workflow.md` |
| Dashboard guide | `src/dashboard/DASHBOARD_GUIDE.md` |

---

## 12. Acceptance Criteria

### Pipeline

- [ ] 3 CSVs generated with specified DQ defects
- [ ] Bronze: raw ingest + metadata
- [ ] Silver: all 4 DQ categories + business logic; flagged records; metrics
- [ ] Gold: 3 required tables + trends SQL
- [ ] Dashboard: 3 charts + queries + guide

### Engineering

- [ ] Config-driven paths and table names
- [ ] Error handling on missing inputs
- [ ] DQ reporting
- [ ] Tests pass
- [ ] README end-to-end setup

### AI / Cursor evidence

- [ ] Spec referenced in implementation
- [ ] Cursor rules present
- [ ] Prompt history captured
- [ ] Phased git commits
- [ ] Documented rejections/corrections of AI suggestions

---

## 13. Assessment Ambiguities and Working Decisions

See `requirements-analysis.md` § Assessment Ambiguities and Working Decisions for the full table.

**Summary of key assumptions:**

| Topic | Working decision |
|-------|------------------|
| Storage | Repo CSVs + config DBFS/UC path |
| Catalog | Unity Catalog with bronze/silver/gold/dq schemas |
| Duplicate handling | Flag all rows in duplicate groups |
| Invalid record storage | `is_valid` + `dq_failure_reasons` on Silver tables |
| Gold input | Valid Silver orders only |
| lifetime_value_actual | Computed from orders |
| Business logic rules | BL-01 to BL-03 (proposed) |
| Trends SQL | Supplementary Gold artefact |
| Pass threshold | Report actual %; no fixed gate |
| Bronze load | Overwrite per run |

---

## 14. Implementation Constraints for Cursor

When prompting Cursor to implement:

1. **Reference this spec** and linked docs — do not invent requirements
2. **Bronze:** no business logic
3. **Silver:** flag, don't delete
4. **Gold:** only the three required outputs are mandatory; trends SQL is supplementary
5. **No scope creep:** no streaming, ML, APIs, orchestration frameworks
6. **Flag ambiguities** before coding if not covered here
7. **Config over hardcoding**
8. **Deterministic data generation** (fixed seed)
9. **Validate generated code** against acceptance criteria before merging

---

## 15. Related Documents

| Document | Purpose |
|----------|---------|
| `requirements-analysis.md` | Full FR/NFR, edge cases, ambiguities |
| `design-notes.md` | Architecture and layer design |
| `data-model.md` | Schemas, keys, grain |
| `data-quality-strategy.md` | Rule catalogue and test plan |
| `cursor-workflow/task-breakdown.md` | Phased implementation tasks |
