# BigQuery SQL Scripts (Part 2 — Medallion Architecture)

This directory holds the SQL scripts for the BigQuery ETL pipeline organized by the Medallion Architecture (`Bronze -> Silver -> Gold`), plus data quality checks and IAM/RLS security policies.

## Folder Structure
- `00_bronze/` — Dataset/raw DDL and ingestion views (`raw_*.sql`) in `bi_raw`.
- `01_staging/` — **Silver layer:** cleaning, type casting, deduplication, quality flags, and `snake_case` standardization (`stg_*.sql`) in `bi_staging`.
- `02_star_schema/` — **Gold layer:** dimension, fact, and KPI mart tables (`dim_*.sql`, `fact_*.sql`, `mart_*.sql`) in `bi_analytics`.
- `03_quality_checks/` — Automated data quality assertions and source reconciliation scripts.
- `04_security_iam/` — IAM/RBAC grants, BigQuery Row-Level Security (RLS) policies, and PII-masked authorized views.

## Naming Conventions
- Datasets: `bi_raw` (Bronze), `bi_staging` (Silver), `bi_analytics` (Gold)
- Raw tables: `raw_<source_table>`
- Staging tables: `stg_<source_table>`
- Dimensions: `dim_<entity>`
- Facts: `fact_<process>`
- Analytical marts / views: `mart_<topic>` / `vw_<audience>_<topic>`
