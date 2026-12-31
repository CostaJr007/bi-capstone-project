---
trigger: always_on
---

# BI Audit Harness Policy (Maker–Checker)

This repository uses an automated, **3-role AI Audit Harness** combining deterministic Python scripts with independent auditor skills checked into Git under `.agents/skills/`:

1. **`bi-etl-auditor`** (`scripts/audit_etl_data.py`) — raw/Gold data integrity, PK/FK checks, domain bounds, anomalies, and Python ground-truth KPIs.
2. **`bi-design-auditor`** (`scripts/audit_bi_design.py`) — PBIR layout bounds, visual overlaps, theme consistency, clean presentation, and truncation risks.
3. **`bi-reconciliation-auditor`** (`scripts/audit_reconciliation.py`) — Star Schema relationships, DAX business rules, `sortByColumn` and concatenation formats, RLS roles, broken visual bindings, and `Key Takeaway` narrative vs Python ground-truth.

## Mandatory Rules

- **Never rely on mental arithmetic** to validate KPIs, margins, or totals; always run the Python auditors (`python scripts/run_all_bi_audits.py`).
- **Separate maker and checker:** after modifying ETL (`sql/`, `data/gold_ml/`), theme (`dashboards/accenture_theme.json`), semantic model (`RetailBI.SemanticModel/**`), or report visuals (`RetailBI.Report/**`), run `python scripts/run_all_bi_audits.py` and confirm `FAIL = 0` before considering the task complete.
- **No silent data fixes:** surface anomalies (e.g., `is_pre_join_purchase`, partial months `2023-09`/`2025-09`, unbalanced store counts in `East`) explicitly instead of silently filtering them out.
- **Keep raw secrets & PII out of Git:** raw CSV/Excel files remain gitignored; auditors must stay runnable on CI without raw files (reporting `SKIP` where expected).
