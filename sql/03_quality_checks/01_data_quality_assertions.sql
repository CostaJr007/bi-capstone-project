-- =============================================================================
-- 01_data_quality_assertions.sql
-- Purpose: Automated BigQuery data quality checks & 100% reconciliation
--          across Bronze (bi_raw), Silver (bi_staging), and Gold (bi_analytics).
-- Fails fast via ASSERT if critical invariants are violated.
-- =============================================================================

-- 1. Primary Key Uniqueness & Non-Nulls (Silver)
ASSERT (SELECT COUNT(*) = COUNT(DISTINCT customer_id) FROM `<PROJECT_ID>.bi_staging.stg_customers`)
  AS 'Duplicate customer_id found in stg_customers';

ASSERT (SELECT COUNT(*) = COUNT(DISTINCT product_id) FROM `<PROJECT_ID>.bi_staging.stg_products`)
  AS 'Duplicate product_id found in stg_products';

ASSERT (SELECT COUNT(*) = COUNT(DISTINCT store_id) FROM `<PROJECT_ID>.bi_staging.stg_stores`)
  AS 'Duplicate store_id found in stg_stores';

ASSERT (SELECT COUNT(*) = COUNT(DISTINCT transaction_id) FROM `<PROJECT_ID>.bi_staging.stg_transactions`)
  AS 'Duplicate transaction_id found in stg_transactions';

-- 2. Referential Integrity (Gold fact -> dimensions)
ASSERT (
  SELECT COUNT(*) = 0
  FROM `<PROJECT_ID>.bi_analytics.fact_sales` f
  LEFT JOIN `<PROJECT_ID>.bi_analytics.dim_customer` c ON f.customer_id = c.customer_id
  WHERE c.customer_id IS NULL
) AS 'Orphan customer_id found in fact_sales';

ASSERT (
  SELECT COUNT(*) = 0
  FROM `<PROJECT_ID>.bi_analytics.fact_sales` f
  LEFT JOIN `<PROJECT_ID>.bi_analytics.dim_product` p ON f.product_id = p.product_id
  WHERE p.product_id IS NULL
) AS 'Orphan product_id found in fact_sales';

ASSERT (
  SELECT COUNT(*) = 0
  FROM `<PROJECT_ID>.bi_analytics.fact_sales` f
  LEFT JOIN `<PROJECT_ID>.bi_analytics.dim_store` s ON f.store_id = s.store_id
  WHERE s.store_id IS NULL
) AS 'Orphan store_id found in fact_sales';

-- 3. Domain & Numeric Validity
ASSERT (
  SELECT COUNT(*) = 0
  FROM `<PROJECT_ID>.bi_analytics.fact_sales`
  WHERE quantity <= 0 OR unit_price <= 0 OR cost_price < 0 OR discount < 0 OR discount >= 1
) AS 'Invalid numeric range found in fact_sales';

-- 4. 100% Row Count Reconciliation: Bronze -> Silver -> Gold
ASSERT (
  (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_raw.raw_transactions`)
  = (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_staging.stg_transactions`)
  AND (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_staging.stg_transactions`)
  = (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_analytics.fact_sales`)
) AS 'Transaction row count mismatch across Medallion layers';

-- 5. Monitoring Summary Table (exposed to BI Director / Data Quality view)
CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.dq_audit_summary` AS
SELECT
  CURRENT_TIMESTAMP() AS audit_run_at,
  (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_raw.raw_transactions`)         AS raw_tx_count,
  (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_staging.stg_transactions`)     AS stg_tx_count,
  (SELECT COUNT(*) FROM `<PROJECT_ID>.bi_analytics.fact_sales`)         AS gold_tx_count,
  (SELECT ROUND(SUM(total_sales), 2) FROM `<PROJECT_ID>.bi_analytics.fact_sales`) AS gold_total_revenue,
  (SELECT ROUND(SUM(profit), 2) FROM `<PROJECT_ID>.bi_analytics.fact_sales`)      AS gold_total_profit,
  (SELECT COUNTIF(is_pre_join_purchase) FROM `<PROJECT_ID>.bi_analytics.fact_sales`) AS anomaly_pre_join_tx_count,
  (SELECT COUNTIF(profit < 0) FROM `<PROJECT_ID>.bi_analytics.fact_sales`)           AS negative_profit_tx_count,
  (SELECT COUNTIF(is_homonym_name) FROM `<PROJECT_ID>.bi_analytics.dim_customer`)    AS homonym_customer_rows;
