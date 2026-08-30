# AI Prompts — Bronze Layer

## Prompt History

### Prompt 1

**Prompt Sent:**

Create PySpark scripts in `src/bronze/` (`01_ingest_customers.py`, `02_ingest_orders.py`, `03_ingest_products.py`, and `ingest_all.py`).

Requirements:
- Read raw CSV files from DBFS or local path into Delta tables.
- Define explicit PySpark schemas (`StructType`) for each source.
- Do not apply cleaning or transformations. Add metadata columns: `_ingestion_timestamp` and `_source_file`.
- Log ingestion counts and target Delta table creation.

**AI Response Summary:**

Implemented Bronze ingestion with shared modules `schemas.py` (explicit `StructType` per entity), `bronze_common.py` (path resolution, CSV read, metadata append, Delta overwrite, logging), and `ingest_tasks.py` (per-entity ingest functions). The four requested scripts are thin CLI entry points / orchestrator:

| Script | Source CSV | Delta table |
|--------|------------|-------------|
| `01_ingest_customers.py` | `customers.csv` | `{catalog}.{schema}.bronze_customers` |
| `02_ingest_orders.py` | `orders.csv` | `{catalog}.{schema}.bronze_orders` |
| `03_ingest_products.py` | `products.csv` | `{catalog}.{schema}.bronze_products` |
| `ingest_all.py` | all three | all three tables |

Configuration via CLI flags or environment variables: `PIPELINE_CATALOG` (default `main`), `PIPELINE_BRONZE_SCHEMA` (default `bronze`), `PIPELINE_SOURCE_PATH` (default repo `data/`). Local paths resolve relative to repo root; DBFS/S3 URIs supported via prefix (`dbfs:`, `s3:`, etc.).

Bronze behaviour: explicit schema read, no business transforms, metadata columns `_ingestion_timestamp` (`current_timestamp()`) and `_source_file` (CSV filename), `CREATE SCHEMA IF NOT EXISTS`, Delta `overwrite`, row-count logging, fail on missing/empty source.

**What I Accepted:**

- Assessment-aligned raw landing: metadata only, overwrite per run, explicit schemas from `data-model.md`.
- User-requested metadata column names `_ingestion_timestamp` and `_source_file` (underscore prefix).
- Config-driven catalog/schema/source path per NFR-3.

**What I Changed:**

- Added supporting modules (`schemas.py`, `bronze_common.py`, `ingest_tasks.py`) because Python cannot import modules named `01_ingest_*.py` from `ingest_all.py`; entity logic lives in `ingest_tasks.py`, requested files remain runnable CLIs.
- Used Hadoop `FileSystem.exists` for source path checks (works for local and DBFS in Spark).

**What I Rejected:**

- Business cleansing, deduplication, or joins in Bronze.
- Schema inference (`inferSchema`) — explicit `StructType` only.
- Design-doc names `ingestion_timestamp` / `source_file_name` — user specified `_ingestion_timestamp` / `_source_file`.

**Validation Performed:**

- Static review against `cursor-workflow/spec.md` Bronze requirements (B-1–B-5) and `data-model.md` column types.
- Pending: run on Databricks workspace with DBFS/Unity Catalog and Delta enabled.

**Final Decision:**

Proceed with shared bronze modules plus four requested scripts; validate end-to-end on Databricks after CSV upload and catalog/schema setup.
