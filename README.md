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
└── dashboards/
    └── README.md                    # Dashboard link, screenshots & notes (Part 3)
```

---

## Deliverables Checklist

### Part 1 — Business Documentation (Due this week on Blackboard)
- [x] `docs/01_stakeholder_requirement_document.md` (SRD)
- [x] `docs/02_project_requirement_document.md` (PRD)
- [x] `docs/03_bi_strategy_document.md` (BI Strategy)

### Part 2 — ETL Pipeline in BigQuery
- [ ] Load raw tables (`Customers`, `Products`, `Stores`, `Transactions`) into `bi_raw` (Bronze)
- [ ] Build staging SQL scripts in `sql/01_staging/` (`bi_staging` — Silver)
- [ ] Build star schema & mart SQL scripts in `sql/02_star_schema/` (`bi_analytics` — Gold)
- [ ] Validate data quality and 100% alignment with source (`sql/03_quality_checks/`)
- [ ] Apply IAM/RBAC, RLS & PII masking policies (`sql/04_security_iam/`)

### Part 3 — Final Dashboard
- [ ] Connect dashboard tool (Looker Studio / Power BI / Tableau) to BigQuery
- [ ] Implement KPIs, calculated fields, and filters
- [ ] Validate < 5s interaction performance and role-based access
