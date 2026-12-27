-- =============================================================================
-- mart_kpis.sql (Gold Layer - bi_analytics)
-- Purpose: Pre-aggregated analytical marts optimized for < 5s dashboard load
--          and answering all 7 SRD business questions (incl. MoM/YoY,
--          discount impact, normalized store performance, and RFM/CLV).
-- =============================================================================

-- 1. Executive Monthly KPIs (MoM & YoY on comparable months)
CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.mart_executive_monthly` AS
WITH monthly AS (
  SELECT
    DATE_TRUNC(transaction_date, MONTH) AS month_start,
    EXTRACT(YEAR FROM transaction_date) AS year,
    EXTRACT(MONTH FROM transaction_date) AS month,
    COUNT(DISTINCT transaction_id) AS transactions,
    COUNT(DISTINCT customer_id)    AS active_customers,
    SUM(quantity)                  AS units_sold,
    ROUND(SUM(gross_sales), 2)     AS gross_revenue,
    ROUND(SUM(discount_amount), 2) AS total_discount,
    ROUND(SUM(total_sales), 2)     AS total_revenue,
    ROUND(SUM(profit), 2)          AS total_profit,
    ROUND(AVG(total_sales), 2)     AS aov,
    ROUND(SAFE_DIVIDE(SUM(profit), SUM(total_sales)), 4) AS profit_margin_pct,
    COUNTIF(is_pre_join_purchase)  AS pre_join_tx_count
  FROM `<PROJECT_ID>.bi_analytics.fact_sales`
  GROUP BY month_start, year, month
)
SELECT
  m.*,
  LAG(m.total_revenue) OVER (ORDER BY m.month_start) AS prev_month_revenue,
  ROUND(SAFE_DIVIDE(
    m.total_revenue - LAG(m.total_revenue) OVER (ORDER BY m.month_start),
    LAG(m.total_revenue) OVER (ORDER BY m.month_start)
  ), 4) AS mom_revenue_growth_pct,
  LAG(m.total_revenue) OVER (PARTITION BY m.month ORDER BY m.year) AS prior_year_same_month_revenue,
  ROUND(SAFE_DIVIDE(
    m.total_revenue - LAG(m.total_revenue) OVER (PARTITION BY m.month ORDER BY m.year),
    LAG(m.total_revenue) OVER (PARTITION BY m.month ORDER BY m.year)
  ), 4) AS yoy_same_month_growth_pct
FROM monthly m
ORDER BY m.month_start;

-- 2. Store & Regional Monthly Performance
CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.mart_store_monthly` AS
SELECT
  DATE_TRUNC(f.transaction_date, MONTH) AS month_start,
  s.region,
  s.store_id,
  s.store_name,
  s.stores_in_region,
  COUNT(DISTINCT f.transaction_id) AS transactions,
  ROUND(SUM(f.total_sales), 2)     AS total_revenue,
  ROUND(SUM(f.profit), 2)          AS total_profit,
  ROUND(AVG(f.total_sales), 2)     AS aov,
  ROUND(SAFE_DIVIDE(SUM(f.profit), SUM(f.total_sales)), 4) AS profit_margin_pct
FROM `<PROJECT_ID>.bi_analytics.fact_sales` f
JOIN `<PROJECT_ID>.bi_analytics.dim_store` s
  ON f.store_id = s.store_id
GROUP BY month_start, s.region, s.store_id, s.store_name, s.stores_in_region;

-- 3. Product Category & Discount Impact Matrix
CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.mart_category_discount` AS
SELECT
  category,
  sub_category,
  discount,
  COUNT(DISTINCT transaction_id) AS transactions,
  SUM(quantity)                  AS units_sold,
  ROUND(SUM(gross_sales), 2)     AS gross_revenue,
  ROUND(SUM(discount_amount), 2) AS total_discount,
  ROUND(SUM(total_sales), 2)     AS total_revenue,
  ROUND(SUM(profit), 2)          AS total_profit,
  ROUND(SAFE_DIVIDE(SUM(profit), SUM(total_sales)), 4) AS profit_margin_pct,
  COUNTIF(profit < 0)            AS negative_profit_tx_count
FROM `<PROJECT_ID>.bi_analytics.fact_sales`
GROUP BY category, sub_category, discount;

-- 4. Customer RFM & CLV (PII-free for Marketing & ML)
CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.mart_customer_rfm_clv` AS
WITH base AS (
  SELECT
    c.customer_id,
    c.gender,
    c.age_band,
    c.city,
    DATE_DIFF(DATE '2025-09-09', c.last_purchase_date, DAY) AS recency_days,
    c.total_transactions AS frequency,
    c.observed_clv       AS monetary_clv,
    c.observed_customer_profit AS customer_profit,
    c.customer_tenure_days,
    c.is_repeat_customer
  FROM `<PROJECT_ID>.bi_analytics.dim_customer` c
),
scored AS (
  SELECT
    *,
    6 - NTILE(5) OVER (ORDER BY recency_days ASC) AS r_score,
    NTILE(5) OVER (ORDER BY frequency ASC)        AS f_score,
    NTILE(5) OVER (ORDER BY monetary_clv ASC)     AS m_score
  FROM base
)
SELECT
  *,
  CONCAT(CAST(r_score AS STRING), CAST(f_score AS STRING), CAST(m_score AS STRING)) AS rfm_code,
  CASE
    WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
    WHEN f_score >= 4 AND m_score >= 3 THEN 'Loyal Customers'
    WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
    WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
    ELSE 'Potential / Core'
  END AS rfm_segment
FROM scored;
