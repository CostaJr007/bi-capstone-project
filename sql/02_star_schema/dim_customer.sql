-- =============================================================================
-- dim_customer.sql (Gold Layer - bi_analytics)
-- Purpose: Customer dimension with age, age_band, join_date, and tenure.
--          Computes customer_tenure_days from first_purchase_date (preferred
--          due to 996 transactions occurring before JoinDate).
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.dim_customer` AS
WITH purchase_stats AS (
  SELECT
    customer_id,
    MIN(transaction_date) AS first_purchase_date,
    MAX(transaction_date) AS last_purchase_date,
    COUNT(*)              AS total_transactions,
    ROUND(SUM(total_sales), 2) AS observed_clv,
    ROUND(SUM(profit), 2)      AS observed_customer_profit
  FROM `<PROJECT_ID>.bi_staging.stg_transactions`
  GROUP BY customer_id
)
SELECT
  c.customer_id,
  c.first_name,   -- PII: protect via Policy Tag / authorized view
  c.last_name,    -- PII: protect via Policy Tag / authorized view
  c.gender,
  c.birth_date,   -- PII: protect via Policy Tag / authorized view
  c.customer_age,
  c.age_band,
  c.city,
  c.join_date,
  p.first_purchase_date,
  p.last_purchase_date,
  DATE_DIFF(DATE '2025-09-09', p.first_purchase_date, DAY) AS customer_tenure_days,
  DATE_DIFF(DATE '2025-09-09', c.join_date, DAY)           AS join_tenure_days,
  p.total_transactions,
  (p.total_transactions > 1) AS is_repeat_customer,
  p.observed_clv,
  p.observed_customer_profit,
  c.is_homonym_name
FROM `<PROJECT_ID>.bi_staging.stg_customers` c
LEFT JOIN purchase_stats p
  ON c.customer_id = p.customer_id;
