# 1.3 BI Strategy Document

**Project:** Enterprise Business Intelligence Solution — National Retail Chain  
**Role:** Lead Business Intelligence (BI) Analyst  
**Phase:** Part 1 — Business Documentation  
**Status:** Refined after data profiling

---

## 1. Strategic Objectives

Build a scalable, repeatable BI solution that supports:
- **Sales optimization**
- **Customer insights**
- **Store performance monitoring**

---

## 2. Key Performance Indicators (KPIs)

| KPI | Primary Audience |
| :--- | :--- |
| **Total Revenue** | CRO, BI Director |
| **Total Profit** | CRO, Product Category Managers |
| **Average Order Value (AOV)** | CRO, Head of Marketing |
| **Revenue by Category** | Product Category Managers |
| **Revenue by Store** | Regional Store Managers |
| **Customer Lifetime Value (CLV)** | Head of Marketing |
| **Discount Impact on Profit** | CRO, Product Category Managers |

---

## 3. Data Governance & Medallion Architecture

- **Medallion Layers (BigQuery):**
  - **Bronze (`bi_raw`):** `raw_<source_table>` — immutable source load with ingestion metadata.
  - **Silver (`bi_staging`):** `stg_<source_table>` — cleaned, typed, deduplicated, and flagged (`is_pre_join_purchase`, `is_partial_year`).
  - **Gold (`bi_analytics`):** `dim_<entity>`, `fact_<process>`, and pre-aggregated `mart_<topic>` views for `< 5s` dashboard performance.
- **Naming Conventions:** Consistent `snake_case` naming across datasets, tables, and columns.
- **Data Quality Checks:** Automated SQL assertions in `sql/03_quality_checks/` for null primary keys, duplicate rows, negative quantities/prices, referential integrity, temporal coherence (`date >= join_date`), negative margins, and 100% reconciliation against `bi_raw` totals.
- **Version Control for SQL Scripts:** All Bronze, Silver, Gold, quality, and security SQL scripts tracked in Git under `sql/`.
- **Access Control & Security Policies (IAM / RBAC / RLS):** Managed in `sql/04_security_iam/`:
  - **Analyst:** Read access to `bi_staging` / `bi_analytics` analytical views and modeling docs; PII (`first_name`, `last_name`, `birth_date`) masked via BigQuery Policy Tags / authorized views.
  - **Manager:** Operational access scoped via **Row-Level Security (RLS)** on `region`/`store_id` (Regional Store Managers) or `category` (Product Category Managers).
  - **Executive:** High-level KPI and strategic aggregated dashboards (`mart_*` / authorized views) without raw PII exposure.

---

## 4. Success Criteria

1. Stakeholders can answer all critical business questions using the dashboard.
2. The ETL pipeline runs reliably without errors.
3. The dashboard is intuitive, responsive (< 5s per interaction), and actionable.
