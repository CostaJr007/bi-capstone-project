# BI Capstone Project — Enterprise Business Intelligence Suite

End-to-end Business Intelligence capstone project for a national retail chain, structured into three phases:

1. **Part 1 — Business Documentation** *(Current focus — Submit on Blackboard)*
2. **Part 2 — ETL Pipeline in BigQuery**
3. **Part 3 — Final Interactive Dashboard** (Looker Studio / Power BI / Tableau)

---

## Project Structure

```text
bi-capstone-project/
├── README.md
├── .gitignore
├── data/
│   └── raw/
│       └── README.md                # Place raw source tables here
├── docs/
│   ├── 01_stakeholder_requirement_document.md   # Part 1.1 (SRD)
│   ├── 02_project_requirement_document.md       # Part 1.2 (PRD)
│   └── 03_bi_strategy_document.md               # Part 1.3 (BI Strategy)
├── sql/
│   ├── README.md                    # BigQuery SQL Medallion guide
│   ├── 00_bronze/                   # Raw ingestion DDL (bi_raw)
│   ├── 01_staging/                  # Silver cleanup & flags (bi_staging)
│   ├── 02_star_schema/              # Gold fact, dim & mart tables (bi_analytics)
│   ├── 03_quality_checks/           # Data quality & reconciliation assertions
│   └── 04_security_iam/             # IAM/RBAC, RLS & PII-masked views
├── dashboards/
│   ├── README.md                    # Dashboard summary, views & targets (Part 3)
│   ├── accenture_theme.json         # Dark-mode Power BI theme
│   ├── 04_tutorial_powerbi_do_zero.md # Step-by-step manual Power BI guide
│   └── powerbi/RetailBI.pbip        # 5-page Power BI Project (PBIR + TMDL)
├── .agents/
│   ├── rules/bi-audit-policy.md     # Maker–Checker BI audit policy
│   └── skills/
│       ├── bi-etl-auditor/          # Independent ETL & data quality auditor skill
│       ├── bi-design-auditor/       # Independent BI design & clean presentation skill
│       └── bi-reconciliation-auditor/ # Backend <-> TMDL <-> Visuals reconciliation skill
├── .github/workflows/bi-audit.yml   # Automated CI running all 3 auditors on push/PR
├── scripts/
│   ├── audit_etl_data.py            # Ground-truth KPI & ETL integrity validator
│   ├── audit_bi_design.py           # Canvas, overlap, theme & truncation validator
│   ├── audit_reconciliation.py      # TMDL, DAX rules, visual bindings & narrative check
│   └── run_all_bi_audits.py         # Consolidated runner (PASS/WARN/FAIL)
└── reports/audit/
    ├── latest_audit_report.md       # Versioned audit evidence report (Markdown)
    └── latest_audit_report.json     # Versioned audit evidence report (JSON)
```

---

## AI Audit Harness (Maker–Checker)

This repository includes a **3-agent AI Audit Harness** that pairs **deterministic Python validators** (zero external dependencies) with **independent auditor skills** (`.agents/skills/`) and **GitHub Actions CI** (`.github/workflows/bi-audit.yml`):

| Auditor | Script | Skill | Scope |
| :--- | :--- | :--- | :--- |
| **ETL & Data Quality** | `scripts/audit_etl_data.py` | `.agents/skills/bi-etl-auditor/SKILL.md` | Raw/Gold schemas, PK/FK integrity, domain bounds, anomalies, partial months, Python ground-truth KPIs |
| **Design & Clean Presentation** | `scripts/audit_bi_design.py` | `.agents/skills/bi-design-auditor/SKILL.md` | Canvas bounds (`1280×720`), visual overlaps, theme hygiene, titles, donut/card truncation risks |
| **Reconciliation & Concatenation** | `scripts/audit_reconciliation.py` | `.agents/skills/bi-reconciliation-auditor/SKILL.md` | Star Schema `1:*`, DAX rules (`REMOVEFILTERS`, weighted margin), `sortByColumn`, RLS roles, visual bindings, `Key Takeaway` claims vs ground-truth |

Run all 3 auditors locally:

```bash
python scripts/run_all_bi_audits.py --require-raw
```

Latest consolidated evidence (`48 PASS · 2 WARN informational · 0 FAIL`; `bi-design-auditor`: `10 PASS · 0 WARN`): [reports/audit/latest_audit_report.md](reports/audit/latest_audit_report.md)

---

## Deliverables Checklist

### Part 1 — Business Documentation (Submit on Blackboard)
- [x] `docs/01_stakeholder_requirement_document.md` (SRD) + PDF in `docs/part1_submission/`
- [x] `docs/02_project_requirement_document.md` (PRD) + PDF in `docs/part1_submission/`
- [x] `docs/03_bi_strategy_document.md` (BI Strategy) + PDF in `docs/part1_submission/`

### Part 2 — ETL Pipeline in BigQuery
- [x] Bronze ingestion DDL (`sql/00_bronze/`)
- [x] Silver staging SQL scripts (`sql/01_staging/`)
- [x] Gold star schema, KPI marts & ML tables (`sql/02_star_schema/`)
- [x] Data quality assertions & 100% reconciliation (`sql/03_quality_checks/` + `scripts/audit_etl_data.py`)
- [x] IAM/RBAC, RLS & PII masking policies (`sql/04_security_iam/`)
- [ ] Replace `<PROJECT_ID>` and run SQL in a live BigQuery project *(if required for cloud evidence/screenshots)*

### Part 3 — Final Dashboard
- [x] Build interactive 5-page Power BI dashboard (`dashboards/powerbi/RetailBI.pbip`) + dark-mode theme
- [x] Implement 21 DAX measures (incl. `YoY Comparable %` and `MoM Comparable %`), `Q/M/D` drill-down, sorted `DiscountTier`, and 7 RLS roles
- [x] Validate accuracy (`0.000000` diff), layout bounds, card-wrap safety, visual bindings & narrative via AI Audit Harness (`48 PASS · 2 WARN · 0 FAIL`)
- [ ] Save final `.pbix` export if single-file submission is required and confirm reporting currency with stakeholders
