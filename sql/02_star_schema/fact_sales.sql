-- =============================================================================
-- fact_sales.sql (Gold Layer - bi_analytics)
-- Purpose: Core star-schema fact table partitioned by transaction_date and
--          clustered by store_id, product_id, customer_id (< 5s BI SLA).
--          Includes denormalized region & category columns to support native
--          BigQuery Row-Level Security (RLS) without cross-table subqueries.
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.fact_sales`
PARTITION BY transaction_date
CLUSTER BY store_id, category, product_id AS
SELECT
  t.transaction_id,
  CAST(FORMAT_DATE('%Y%m%d', t.transaction_date) AS INT64) AS date_key,
  t.transaction_date,
  t.customer_id,
  t.product_id,
  t.store_id,
  s.region,         -- Supports Regional Store Manager RLS directly on fact
  p.category,       -- Supports Product Category Manager RLS directly on fact
  p.sub_category,
  t.payment_method,
  t.quantity,
  t.discount,
  t.unit_price,
  t.cost_price,
  t.gross_sales,
  t.discount_amount,
  t.total_sales,
  t.total_cost,
  t.profit_per_unit,
  t.profit,
  t.profit_margin_pct,
  t.is_pre_join_purchase,
  t.is_partial_year
FROM `<PROJECT_ID>.bi_staging.stg_transactions` t
JOIN `<PROJECT_ID>.bi_analytics.dim_store` s
  ON t.store_id = s.store_id
JOIN `<PROJECT_ID>.bi_analytics.dim_product` p
  ON t.product_id = p.product_id;
