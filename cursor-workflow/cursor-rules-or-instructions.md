# Cursor Rules and Instructions

> Engineering guidance for AI-assisted implementation of this assessment project.

## Canonical Reference

- Treat `cursor-workflow/spec.md` as the **canonical specification**.
- Also consult: `requirements-analysis.md`, `design-notes.md`, `data-model.md`, `data-quality-strategy.md`.
- When in doubt, flag ambiguity rather than inventing requirements.

## Before Making Changes

- Inspect existing files before modifying them.
- Read the relevant section of the spec for the layer you are implementing.
- Confirm the task aligns with `cursor-workflow/task-breakdown.md`.

## Requirements Discipline

- Do not invent assessment requirements.
- Do not add streaming, ML, APIs, or orchestration frameworks unless explicitly required.
- Ask for clarification when requirements are genuinely ambiguous.
- Distinguish assessment requirements from documented assumptions.

## Medallion Layer Rules

### Bronze

- Keep Bronze raw and unchanged.
- Do not perform business transformations in Bronze.
- Allowed additions: technical metadata only (`ingestion_timestamp`, `source_file_name`).

### Silver

- Silver performs validation and cleansing/standardization.
- Do not silently delete bad records.
- Preserve quality failures using explicit flags/reason fields (`is_valid`, `dq_failure_reasons`).
- Generate data quality metrics with pass/fail percentages.

### Gold

- Gold contains business-ready aggregations from valid Silver data only.
- Three required aggregation outputs are mandatory; `03_daily_weekly_trends.sql` is supplementary.

## Code Quality

- Maintain traceability of transformations.
- Use explicit schemas where appropriate.
- Avoid unnecessary schema inference in production-oriented code.
- Prefer modular and testable functions.
- Avoid duplicated logic.
- Use meaningful names.
- Use configuration/constants for repeated values.
- Include appropriate error handling.
- Include logging for important pipeline operations.
- Keep SQL readable and maintainable.

## AI-Assisted Development

- Validate generated code before considering the task complete.
- Never claim that code works without evidence.
- Add or update tests when behaviour changes.
- Document important AI suggestions that were rejected or modified.
- Do not expose real customer PII or confidential information to AI tools.
- Keep implementation within the assessment scope.

## Prompt Hygiene

When requesting implementation, include:

1. Reference to `cursor-workflow/spec.md`
2. The specific phase/task from `task-breakdown.md`
3. Explicit constraints (no scope creep, Bronze raw, Silver flag-only)
4. Expected validation steps

Log prompts and decisions in the relevant `ai-prompts/<activity>.md` file.

---

## AI Output Review Checklist

Before accepting AI-generated code, answer:

- [ ] **Does this satisfy the specification?** — Matches `cursor-workflow/spec.md` and acceptance criteria
- [ ] **Does this introduce an unsupported requirement?** — No streaming, ML, APIs, extra frameworks, or invented rules
- [ ] **Does this preserve the Medallion separation?** — Bronze raw; Silver validates; Gold aggregates
- [ ] **Does this correctly handle bad data?** — Flags and retains failures; no silent deletion
- [ ] **Is the logic testable?** — Functions are modular; fixtures can be applied
- [ ] **Are edge cases handled?** — Missing files, empty inputs, duplicate keys, orphan FKs
- [ ] **Can I explain this code myself?** — Understand every line before committing
- [ ] **What did I validate before accepting it?** — Tests run, row counts checked, DQ metrics verified, or explicit reason not yet validated

## Rejection Log

When rejecting AI output, record in `ai-prompts/<activity>.md`:

- What was proposed
- Why it was rejected
- What was done instead
