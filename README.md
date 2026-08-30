# Databricks Medallion Pipeline

E-commerce sales data pipeline implementing Bronze → Silver → Gold Medallion Architecture on Databricks, with data quality validation and a SQL Dashboard.

## Overview

This project ingests customer, order, and product data from CSV files, lands raw data in Bronze, validates and flags quality issues in Silver, produces business aggregations in Gold, and exposes insights through a Databricks SQL Dashboard.

**Status:** Repository scaffolded. Pipeline implementation not yet started.

## Business Problem

An e-commerce company needs a reliable batch pipeline to process daily sales data from three operational sources while handling intentional data quality issues transparently and producing business-ready analytics.

## Architecture

```
CSV (S3/DBFS) → Bronze (raw) → Silver (validated + flagged) → Gold (aggregations) → SQL Dashboard
```

See `design-notes.md` and `cursor-workflow/spec.md` for full architecture details.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Databricks | Pipeline runtime |
| PySpark / Python | Ingestion and validation |
| SQL | Gold aggregations and dashboard queries |
| Delta Lake | Storage format |
| CSV | Source files |
| Databricks SQL Dashboard | Visualizations |

## Repository Structure

```
├── requirements-analysis.md      # Requirements and acceptance criteria
├── design-notes.md               # Architecture and design
├── data-model.md                 # Schemas and relationships
├── data-quality-strategy.md      # DQ rules and test plan
├── cursor-workflow/              # Canonical spec and Cursor workflow
├── src/
│   ├── data_generation/          # Sample data generator
│   ├── bronze/                   # Raw ingestion
│   ├── silver/                   # DQ validation
│   ├── gold/                     # Business aggregations
│   └── dashboard/                # Dashboard SQL and guide
├── data/                         # CSV source files
├── database/                     # Schema DDL and setup notes
├── tests/                        # Unit and pipeline tests
└── ai-prompts/                   # AI prompt history
```

## Data Sources

| File | ~Rows | Description |
|------|-------|-------------|
| `data/customers.csv` | 10,000 | Customer master data |
| `data/orders.csv` | 100,000 | Order transactions |
| `data/products.csv` | 500 | Product catalog |

_To be completed during implementation — CSV files not yet generated._

## Data Quality

Silver layer validates completeness, uniqueness, referential integrity, type correctness, and business logic. Bad records are flagged, not silently deleted.

See `data-quality-strategy.md` for the full rule catalogue.

## Bronze Layer

Raw CSV ingestion with ingestion metadata. No business transformations.

_To be completed during implementation._

## Silver Layer

Data quality validation with `is_valid` and `dq_failure_reasons` fields. DQ metrics with pass/fail percentages.

_To be completed during implementation._

## Gold Layer

Three required business aggregations:

1. Sales by Product
2. Revenue by Customer
3. Customer Segmentation

Plus supplementary `03_daily_weekly_trends.sql`.

_To be completed during implementation._

## Dashboard

Three required visualizations:

1. Top 10 products by revenue (bar chart)
2. Customer revenue distribution (histogram)
3. Customer segmentation (pie chart)

_To be completed during implementation._

## Testing

Unit tests for DQ rules and pipeline logic.

_To be completed during implementation._

## Setup Instructions

_To be completed during implementation._

Prerequisites (anticipated):

- Databricks workspace access
- Unity Catalog (or equivalent) permissions
- Python 3.x for local testing

## Running the Pipeline

_To be completed during implementation._

## Validation

_To be completed during implementation._

See `requirements-analysis.md` § Definition of Done for acceptance criteria.

## AI-Assisted Development Workflow

This project was developed with Cursor AI assistance. Workflow documentation:

| Document | Purpose |
|----------|---------|
| `cursor-workflow/spec.md` | Canonical technical specification |
| `cursor-workflow/project-context.md` | Persistent project context |
| `cursor-workflow/cursor-rules-or-instructions.md` | Engineering rules for AI-assisted development |
| `cursor-workflow/task-breakdown.md` | Phased implementation plan |
| `ai-prompts/` | Activity-specific prompt history |
| `tool-workflow.md` | Tool usage summary |
| `final-ai-usage-summary.md` | Final AI usage report |

## Troubleshooting

See `debugging-notes.md`.

_To be completed during implementation._

## Assessment Artifacts

| Artefact | Location | Status |
|----------|----------|--------|
| Requirements analysis | `requirements-analysis.md` | Complete |
| Design documentation | `design-notes.md` | Complete |
| Data model | `data-model.md` | Complete |
| Data quality strategy | `data-quality-strategy.md` | Complete |
| Canonical specification | `cursor-workflow/spec.md` | Complete |
| Task breakdown | `cursor-workflow/task-breakdown.md` | Complete |
| AI prompt history | `ai-prompts/` | Templates only |
| Debugging notes | `debugging-notes.md` | Template only |
| Reflection | `reflection.md` | Template only |
| Final AI usage summary | `final-ai-usage-summary.md` | Template only |
| Pipeline implementation | `src/` | Not started |
| Sample data | `data/` | Not generated |
| Dashboard | Databricks workspace | Not created |
