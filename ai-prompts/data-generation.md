# AI Prompts — Data Generation

## Prompt History

### Prompt 1 — Phase 3 design (strategy only)

**Prompt Sent:**

Design and validate the sample-data generation strategy. Create `DATA_GENERATION_NOTES.md` with defect matrix, seed strategy, and validation plan. Do not implement generator or CSVs yet.

**AI Response Summary:**

Produced comprehensive generation strategy: products → customers → orders pipeline, disjoint defect pools, clone-based duplicates, seed `20260830`, and pre-export validation checklist.

**What I Accepted:**

- Two-phase approach (clean base + defect injection)
- Disjoint order defect pools
- Clone-only duplicate strategy
- Exact row counts and defect counts from assessment
- Reserved orphan ID range 900001+

**What I Changed:**

- Reviewed and approved working decisions before implementation

**What I Rejected:**

- N/A (design phase)

**Validation Performed:**

- Cross-checked defect matrix against `cursor-workflow/spec.md` and `data-quality-strategy.md`

**Final Decision:**

Approved strategy document as implementation blueprint.

---

### Prompt 2 — Phase 3 implementation

**Prompt Sent:**

Write `src/data_generation/generate_sample_data.py` using Python's Faker and pandas/PySpark. Generate 3 CSV files into `data/` with exact intentional DQ issues (~700 defective rows). Update `DATA_GENERATION_NOTES.md` and log to this file.

**AI Response Summary:**

Implemented `generate_sample_data.py` with Faker + pandas generation, pandas validation (required), PySpark validation (optional when Java available), and CSV export. Generated all three files with exact defect counts.

**What I Accepted:**

- Faker for synthetic names and product phrases
- pandas for generation, validation, and CSV write
- PySpark for supplementary Spark validation
- Fixed seed `20260830` with documented sub-seed offsets
- Disjoint defect injection per approved strategy
- `requirements.txt` with pinned versions (faker, pandas, pyspark, numpy)

**What I Changed:**

- Added pandas validation as required path (PySpark fails without Java locally)
- PySpark validation skips gracefully with clear message when Java unavailable
- Emails use `customer{id}@example.invalid` instead of Faker emails (deterministic, non-PII)

**What I Rejected:**

- Faker emails (replaced with deterministic synthetic pattern for reproducibility and PII safety)
- Failing entire run when Java is missing (pandas validation is sufficient for local dev)

**Validation Performed:**

- Ran `python src/data_generation/generate_sample_data.py` successfully
- Verified row counts: 500 / 10,000 / 100,000
- Verified defect counts: 50 NULL email, 10 dup customer, 100 NULL customer_id, 200 NULL product_id, 50 orphan customer, 30 orphan product, 20 dup order
- Recorded SHA-256 checksums in `DATA_GENERATION_NOTES.md`

**Final Decision:**

Accepted implementation. CSVs generated and validated. Ready for Bronze ingestion phase.
