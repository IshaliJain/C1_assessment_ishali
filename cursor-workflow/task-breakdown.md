# Implementation Task Breakdown

> Sequential phases for Cursor-assisted development.  
> Reference: `cursor-workflow/spec.md`

---

## Phase 1 — Requirements and Design

| Field | Detail |
|-------|--------|
| **Objective** | Establish specification, data model, DQ strategy, and design docs |
| **Expected input** | Assessment requirements |
| **Expected output** | `requirements-analysis.md`, `design-notes.md`, `data-model.md`, `data-quality-strategy.md`, `cursor-workflow/spec.md`, `cursor-workflow/task-breakdown.md` |
| **Validation required** | Review ambiguities; confirm working decisions; no pipeline code |
| **Likely files affected** | Root-level assessment docs, `cursor-workflow/` |
| **Suggested Git commit** | `docs: add requirements, design, data model and DQ strategy` |

### Tasks

- [x] 1.1 Write requirements analysis with acceptance criteria
- [x] 1.2 Write design notes and architecture
- [x] 1.3 Document data model
- [x] 1.4 Document DQ strategy and rule catalogue
- [x] 1.5 Create canonical spec and task breakdown
- [ ] 1.6 Human review of assumptions and ambiguities

---

## Phase 2 — Repository Foundation

| Field | Detail |
|-------|--------|
| **Objective** | Scaffold repo structure, Cursor workflow, gitignore, README skeleton |
| **Expected input** | Approved spec |
| **Expected output** | Directory scaffold, `.gitignore`, `README.md`, `cursor-workflow/`, `ai-prompts/`, empty placeholders under `src/` |
| **Validation required** | All directories and placeholders exist; no business logic |
| **Likely files affected** | Root, `src/`, `tests/`, `database/`, `data/`, `cursor-workflow/`, `ai-prompts/` |
| **Suggested Git commit** | `chore: scaffold repository structure and Cursor workflow` |

### Tasks

- [x] 2.1 Create directory structure per assessment layout
- [x] 2.2 Add empty implementation placeholders under `src/`
- [x] 2.3 Add Cursor workflow files (`project-context.md`, `cursor-rules-or-instructions.md`)
- [x] 2.4 Add AI prompt history templates under `ai-prompts/`
- [x] 2.5 Add `.gitignore`
- [x] 2.6 Add README skeleton
- [x] 2.7 Remove redundant `docs/` directory after preserving canonical content

---

## Phase 3 — Sample Data Generation

| Field | Detail |
|-------|--------|
| **Objective** | Deterministic generator producing 3 CSVs with exact intentional DQ issues |
| **Expected input** | Data model, DQ strategy issue counts |
| **Expected output** | `src/data_generation/generate_sample_data.py`, `data/customers.csv`, `data/orders.csv`, `data/products.csv` |
| **Validation required** | Row counts ~10k/100k/500; exact fail counts per rule; fixed seed reproducibility |
| **Likely files affected** | `src/data_generation/`, `data/`, `tests/test_data_quality.py` |
| **Suggested Git commit** | `feat: add deterministic sample data generator with intentional DQ issues` |

### Tasks

- [ ] 3.1 Implement `generate_sample_data.py` with fixed seed
- [ ] 3.2 Inject intentional defects per `data-quality-strategy.md`
- [ ] 3.3 Generate CSV files into `data/`
- [ ] 3.4 Document generation in `DATA_GENERATION_NOTES.md`
- [ ] 3.5 Unit test: verify DQ issue counts match assessment

---

## Phase 4 — Database/Schema Setup

| Field | Detail |
|-------|--------|
| **Objective** | Create catalog, schemas, and DDL for Bronze/Silver/Gold/DQ tables |
| **Expected input** | Data model |
| **Expected output** | `database/schema.sql`, `database/setup-notes.md` |
| **Validation required** | DDL runs in Databricks; schemas exist |
| **Likely files affected** | `database/` |
| **Suggested Git commit** | `feat: add catalog schema setup and DDL scripts` |

### Tasks

- [ ] 4.1 Write CREATE SCHEMA statements
- [ ] 4.2 Write Bronze table DDL
- [ ] 4.3 Write Silver table DDL (with DQ columns)
- [ ] 4.4 Write Gold table DDL
- [ ] 4.5 Write DQ metrics table DDL
- [ ] 4.6 Validate setup in Databricks

---

## Phase 5 — Bronze Ingestion

| Field | Detail |
|-------|--------|
| **Objective** | Raw CSV → Bronze Delta with ingestion metadata |
| **Expected input** | CSVs on DBFS/UC path, Bronze DDL |
| **Expected output** | `src/bronze/01_ingest_customers.py`, `02_ingest_orders.py`, `03_ingest_products.py`, `ingest_all.py` |
| **Validation required** | Row counts match CSV; no cleansing; metadata present; error on missing file |
| **Likely files affected** | `src/bronze/`, `tests/test_pipeline.py` |
| **Suggested Git commit** | `feat: implement Bronze raw CSV ingestion with metadata logging` |

### Tasks

- [ ] 5.1 Implement per-entity ingest modules
- [ ] 5.2 Add error handling for missing/empty files
- [ ] 5.3 Implement `ingest_all.py` orchestrator
- [ ] 5.4 Unit/smoke test with fixtures

---

## Phase 6 — Silver Quality Validation

| Field | Detail |
|-------|--------|
| **Objective** | Implement completeness, uniqueness, RI, type validation |
| **Expected input** | Bronze tables, DQ rules |
| **Expected output** | `src/silver/01`–`04` modules, `create_silver_tables.py` |
| **Validation required** | All intentional issues flagged; `is_valid`/`dq_failure_reasons` populated; no silent deletes |
| **Likely files affected** | `src/silver/`, `tests/test_data_quality.py` |
| **Suggested Git commit** | `feat: implement Silver DQ validation with record flagging` |

### Tasks

- [ ] 6.1 Implement completeness rules (C-01 to C-03)
- [ ] 6.2 Implement uniqueness rules (U-01, U-02)
- [ ] 6.3 Implement RI rules (RI-01, RI-02)
- [ ] 6.4 Implement type validation (T-01 to T-04)
- [ ] 6.5 Write Silver output with flag columns
- [ ] 6.6 Unit tests per rule with fixtures

---

## Phase 7 — Business Logic Validation

| Field | Detail |
|-------|--------|
| **Objective** | Implement `05_quality_business_logic.py` |
| **Expected input** | Silver orders, proposed BL rules |
| **Expected output** | `src/silver/05_quality_business_logic.py` |
| **Validation required** | BL rules flag correctly; integrated into Silver `dq_failure_reasons` |
| **Likely files affected** | `src/silver/05_quality_business_logic.py`, `tests/test_data_quality.py` |
| **Suggested Git commit** | `feat: add Silver business-logic quality validation` |

### Tasks

- [ ] 7.1 Implement BL-01 amount consistency
- [ ] 7.2 Implement BL-02 payment date ordering
- [ ] 7.3 Implement BL-03 completed/payment rule
- [ ] 7.4 Integrate with Silver validation pipeline
- [ ] 7.5 Unit tests for each rule

---

## Phase 8 — Quality Reporting

| Field | Detail |
|-------|--------|
| **Objective** | Generate DQ metrics with pass/fail percentages |
| **Expected input** | Silver validation results |
| **Expected output** | DQ summary metrics written to `dq` schema |
| **Validation required** | Metrics match expected fail rates for intentional issues |
| **Likely files affected** | `src/silver/create_silver_tables.py`, `tests/test_data_quality.py` |
| **Suggested Git commit** | `feat: add data quality metrics and reporting` |

### Tasks

- [ ] 8.1 Implement per-rule metrics aggregation
- [ ] 8.2 Implement per-table pass rate
- [ ] 8.3 Write to DQ summary table
- [ ] 8.4 Test expected percentages on fixtures

---

## Phase 9 — Gold Aggregations

| Field | Detail |
|-------|--------|
| **Objective** | Build three required Gold tables + trends SQL |
| **Expected input** | Valid Silver data |
| **Expected output** | `src/gold/01`–`04` SQL files, `create_gold_tables.py` |
| **Validation required** | Correct columns; valid orders only; metric sanity checks |
| **Likely files affected** | `src/gold/`, `tests/test_pipeline.py` |
| **Suggested Git commit** | `feat: implement Gold business aggregations and daily/weekly trends SQL` |

### Tasks

- [ ] 9.1 Implement `01_sales_by_product.sql`
- [ ] 9.2 Implement `02_revenue_by_customer.sql` with `lifetime_value_actual`
- [ ] 9.3 Implement `04_customer_segmentation.sql`
- [ ] 9.4 Implement `03_daily_weekly_trends.sql`
- [ ] 9.5 Unit tests for aggregation logic

---

## Phase 10 — Dashboard

| Field | Detail |
|-------|--------|
| **Objective** | Dashboard SQL, visualizations, configuration guide |
| **Expected input** | Gold tables |
| **Expected output** | `src/dashboard/dashboard_queries.sql`, `src/dashboard/DASHBOARD_GUIDE.md` |
| **Validation required** | 3 required charts render; queries match Gold schema |
| **Likely files affected** | `src/dashboard/` |
| **Suggested Git commit** | `feat: add dashboard SQL queries and configuration guide` |

### Tasks

- [ ] 10.1 SQL: Top 10 products by revenue
- [ ] 10.2 SQL: Customer revenue distribution (histogram bins)
- [ ] 10.3 SQL: Customer segmentation pie
- [ ] 10.4 Complete dashboard configuration guide
- [ ] 10.5 Create dashboard in Databricks workspace

---

## Phase 11 — Testing

| Field | Detail |
|-------|--------|
| **Objective** | Complete test suite |
| **Expected input** | All modules |
| **Expected output** | `tests/test_data_quality.py`, `tests/test_pipeline.py` |
| **Validation required** | All tests pass; DQ counts verified |
| **Likely files affected** | `tests/` |
| **Suggested Git commit** | `test: add unit tests for DQ rules and pipeline` |

### Tasks

- [ ] 11.1 Expand fixtures for all rule types
- [ ] 11.2 Integration smoke test in Databricks (optional)
- [ ] 11.3 Document test execution in README

---

## Phase 12 — Documentation and AI Workflow

| Field | Detail |
|-------|--------|
| **Objective** | Complete README, AI artefacts, reflection |
| **Expected input** | Working pipeline |
| **Expected output** | `README.md`, `debugging-notes.md`, `reflection.md`, `final-ai-usage-summary.md`, `ai-prompts/` |
| **Validation required** | End-to-end setup reproducible from README |
| **Likely files affected** | Root docs, `ai-prompts/` |
| **Suggested Git commit** | `docs: complete README and AI-assisted workflow documentation` |

### Tasks

- [ ] 12.1 Finalize README with setup and run order
- [ ] 12.2 Complete prompt history in `ai-prompts/`
- [ ] 12.3 Write debugging notes
- [ ] 12.4 Write reflection and AI usage summary
- [ ] 12.5 Update `tool-workflow.md`

---

## Phase 13 — Final Validation

| Field | Detail |
|-------|--------|
| **Objective** | Run Definition of Done checklist; fix gaps |
| **Expected input** | Complete repository |
| **Expected output** | Signed-off assessment submission |
| **Validation required** | All acceptance criteria in `spec.md` §12 |
| **Likely files affected** | Any gaps found |
| **Suggested Git commit** | `chore: final validation and assessment readiness` |

### Tasks

- [ ] 13.1 Run full pipeline in Databricks
- [ ] 13.2 Verify DQ metrics vs intentional issue counts
- [ ] 13.3 Verify dashboard
- [ ] 13.4 Run pytest
- [ ] 13.5 Complete Definition of Done checklist

---

## Dependency Graph

```
Phase 1 → Phase 2 → Phase 3 → Phase 4 → Phase 5 → Phase 6 → Phase 7 → Phase 8 → Phase 9 → Phase 10
                                                                              ↘
                                                                        Phase 11 (parallel after 6+)
Phase 12 (after 10) → Phase 13
```

---

## Cursor Prompt Template (per phase)

```
Implement [Phase X / Task Y] for the Databricks Medallion pipeline.

Reference:
- cursor-workflow/spec.md
- data-quality-strategy.md (if Silver/DQ)
- data-model.md (if schema)

Constraints:
- No scope creep (no streaming, ML, APIs, orchestration frameworks)
- Bronze: raw only
- Silver: flag, don't delete
- Config over hardcoding

Deliver:
- [expected output from task breakdown]

Validate:
- [validation required from task breakdown]
```
