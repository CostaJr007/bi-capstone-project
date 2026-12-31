# BI Capstone Project — Enterprise Business Intelligence Suite

End-to-end Business Intelligence capstone project for a national retail chain, structured into three phases:

1. **Part 1 — Business Documentation** (`docs/`)
2. **Part 2 — ETL Pipeline in BigQuery** (`sql/` — Medallion Bronze → Silver → Gold)
3. **Part 3 — Interactive Dashboard & Governance** (`dashboards/index.html` + Power BI Project `.pbip`/TMDL)

---

## Visual Preview

Explore the **6-tab interactive dashboard** directly in your browser (desktop or mobile — no Power BI Desktop required):

- **Live Interactive Dashboard (GitHub Pages):** https://costajr007.github.io/bi-capstone-project/  
  *(Served from `dashboards/index.html` via `.github/workflows/pages.yml` — zero external JS dependencies, offline-safe Chart.js 4.4.4, no raw PII, live IAM/RLS role switcher, Dark/Light toggle, and interactive Break-Even Discount Simulator. Enable once in **Settings → Pages → Build and deployment → Source: `GitHub Actions`**.)*
- **Key Metrics (real dataset, `5,000` tx · `2023-09-10` to `2025-09-09`):** Net Revenue **`14.30M`** · Total Profit **`3.83M`** (**`26.75%`** margin) · AOV **`2,860.38`** · Comparable YoY **`+7.85%`** · Latest MoM **`-3.86%`** · Pre-JoinDate flagged rows **`996`** (`19.9%`).

![Executive Overview — KPIs, full-month revenue/profit trend, and payment mix](docs/assets/preview_01_executive_overview.png)
*Tab 1 — Executive Overview: Net Revenue (`14.30M`), Total Profit (`3.83M`), margin (`26.75%`), full-month trend (`2023-09` & `2025-09` excluded from trendlines), and payment mix donut.*

![Stores & Regions — Regional normalization correcting the 2-store East trap](docs/assets/preview_03_stores_regions.png)
*Tab 3 — Stores & Regions: compares raw regional revenue vs. normalized `Avg Revenue per Store` (`East` has 2 stores; `S003 West` leads per store).*

![ML & Discount Lab — MA-3m forecast (95% CI) and interactive Break-Even Discount Simulator](docs/assets/preview_05_ml_discount_lab.png)
*Tab 5 — ML & Discount Lab: statistically honest `MA-3m` baseline (`WAPE 8.12%`, 95% CI) and live Break-Even lift simulator (`+91.7%` Electronics at 15% off).*

![Data Quality & IAM — Medallion reconciliation, anomaly breakdown, and RBAC/RLS matrix](docs/assets/preview_06_data_quality_iam.png)
*Tab 6 — Data Quality & IAM: 100% reconciliation (`5,000` rows), 3-layer anomaly flags (`996` pre-JoinDate, `62` IQR spikes, `98` IsolationForest outliers), and BigQuery IAM/RLS matrix.*

<details>
<summary><strong>More views (Products &amp; Categories · Customers &amp; Marketing)</strong></summary>

<br>

![Products & Categories — Top/Bottom 10 SKUs by profit and category discount matrix](docs/assets/preview_02_products_categories.png)
*Tab 2 — Products & Categories: Top 10 vs. Bottom 10 SKUs by profit (`P023`, `P045`, `P024` lead; 0 negative-profit SKUs).*

![Customers & Marketing — CLV, 100% repeat rate, RFM cohorts, and K-Means clusters](docs/assets/preview_04_customers_marketing.png)
*Tab 4 — Customers & Marketing: `Avg Observed CLV` (`71,509.52`), `100.0%` repeat buyers, demographic breakdown, and RFM segments (`22` At Risk).*

</details>

> *Note on minor precision rounding:* the standalone HTML suite shows `14,301,903.57` (per-row rounded line items), while the Python ground-truth / Power BI TMDL measures compute `14,301,903.15` (unrounded line items; `0.42` rounding delta across 5,000 rows).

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
│   ├── 03_bi_strategy_document.md               # Part 1.3 (BI Strategy)
│   ├── Enterprise_Retail_BI_Stakeholder_Report.pdf # 7-page executive report
│   └── assets/preview_*.png                     # Real Playwright screenshots of HTML suite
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
├── .github/workflows/
│   ├── bi-audit.yml                 # Automated CI running all 3 auditors on push/PR
│   └── pages.yml                    # Deploys dashboards/index.html to GitHub Pages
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
- [x] Interactive 6-tab HTML Executive Suite (`dashboards/index.html`) configured for GitHub Pages (`.github/workflows/pages.yml`)
- [x] Real preview screenshots captured under `docs/assets/` (Playwright, zero mock data)
- [x] Power BI Project source artifacts (`dashboards/powerbi/RetailBI.pbip`, PBIR JSON + TMDL semantic model, 5 pages, dark-mode theme)
- [x] 21 DAX measures (incl. `YoY Comparable %` and `MoM Comparable %`), `Q/M/D` drill-down, sorted `DiscountTier`, and 7 RLS roles (defined in TMDL)
- [x] Validate accuracy (`0.000000` diff), layout bounds, card-wrap safety, visual bindings & narrative via AI Audit Harness (`48 PASS · 2 WARN · 0 FAIL`)
- [ ] Optional: export a compiled single-file `.pbix` from Power BI Desktop (only `.pbip`/TMDL source artifacts are committed to Git) and confirm reporting currency with stakeholders
