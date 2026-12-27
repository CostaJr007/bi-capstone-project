-- =============================================================================
-- 01_rbac_and_authorized_views.sql (Security & IAM)
-- Purpose: Implement Role-Based Access Control (RBAC) for:
--            - Analyst   (analytical views, PII masked)
--            - Manager   (operational access; paired with RLS in 02_*.sql)
--            - Executive (high-level KPI views, zero PII)
-- Replace <PROJECT_ID> and group emails with real Google Workspace/IAM groups.
-- =============================================================================

-- 1. PII-Masked Customer View for Analysts & Marketing (no raw name/birth_date)
CREATE OR REPLACE VIEW `<PROJECT_ID>.bi_analytics.vw_analyst_customer_masked` AS
SELECT
  customer_id,
  CONCAT(SUBSTR(first_name, 1, 1), '***') AS first_name_masked,
  CONCAT(SUBSTR(last_name, 1, 1), '***')  AS last_name_masked,
  gender,
  customer_age,
  age_band,
  city,
  join_date,
  first_purchase_date,
  last_purchase_date,
  customer_tenure_days,
  total_transactions,
  is_repeat_customer,
  observed_clv,
  observed_customer_profit
FROM `<PROJECT_ID>.bi_analytics.dim_customer`;

-- 2. Executive KPI View (aggregated, zero PII, aligned to CRO & BI Director)
CREATE OR REPLACE VIEW `<PROJECT_ID>.bi_analytics.vw_executive_overview` AS
SELECT
  month_start,
  year,
  month,
  transactions,
  active_customers,
  units_sold,
  gross_revenue,
  total_discount,
  total_revenue,
  total_profit,
  aov,
  profit_margin_pct,
  mom_revenue_growth_pct,
  yoy_same_month_growth_pct
FROM `<PROJECT_ID>.bi_analytics.mart_executive_monthly`;

-- 3. Dataset / View-Level IAM Grants (Principle of Least Privilege)
-- BI Pipeline / Service Account (full control on Bronze, Silver, Gold)
-- GRANT `roles/bigquery.dataEditor` ON SCHEMA `<PROJECT_ID>.bi_raw`       TO 'serviceAccount:bi-etl-sa@<PROJECT_ID>.iam.gserviceaccount.com';
-- GRANT `roles/bigquery.dataEditor` ON SCHEMA `<PROJECT_ID>.bi_staging`   TO 'serviceAccount:bi-etl-sa@<PROJECT_ID>.iam.gserviceaccount.com';
-- GRANT `roles/bigquery.dataEditor` ON SCHEMA `<PROJECT_ID>.bi_analytics` TO 'serviceAccount:bi-etl-sa@<PROJECT_ID>.iam.gserviceaccount.com';

-- Analyst role: read-only on masked view + analytical star schema (no raw PII)
GRANT `roles/bigquery.dataViewer`
  ON VIEW `<PROJECT_ID>.bi_analytics.vw_analyst_customer_masked`
  TO 'group:bi-analysts@example.com';

GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.fact_sales`
  TO 'group:bi-analysts@example.com';

GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.mart_customer_rfm_clv`
  TO 'group:bi-analysts@example.com';

GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.dq_audit_summary`
  TO 'group:bi-analysts@example.com';

-- Executive role: read-only on aggregated executive views & category/store marts
GRANT `roles/bigquery.dataViewer`
  ON VIEW `<PROJECT_ID>.bi_analytics.vw_executive_overview`
  TO 'group:bi-executives@example.com';

GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.mart_category_discount`
  TO 'group:bi-executives@example.com';

-- Manager role: read-only on fact_sales (further restricted by RLS in 02_row_level_security.sql)
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.fact_sales`
  TO 'group:bi-regional-managers@example.com';

GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.fact_sales`
  TO 'group:bi-category-managers@example.com';

-- =============================================================================
-- Note on BigQuery Column-Level Security (Policy Tags):
-- Attach Data Catalog taxonomy tag `pii_restricted` to:
--   - bi_analytics.dim_customer.first_name
--   - bi_analytics.dim_customer.last_name
--   - bi_analytics.dim_customer.birth_date
-- Grant `roles/datacatalog.categoryFineGrainedReader` ONLY to authorized
-- privacy/data-steward principals.
-- =============================================================================
