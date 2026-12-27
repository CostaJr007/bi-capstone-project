-- =============================================================================
-- pred_tables.sql (Gold Layer - bi_analytics | Predictive & ML Outputs)
-- Purpose: PII-free tables populated by scripts/run_predictive_pipeline.py
--          (or scheduled BigQuery ML / Python job) for the dashboard.
-- Tables:
--   - pred_sales_forecast
--   - pred_customer_segments
--   - pred_discount_breakeven
--   - pred_anomaly_flags
-- =============================================================================

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_analytics.pred_sales_forecast` (
  period_month     DATE,
  granularity      STRING,    -- 'monthly'
  model_name       STRING,    -- e.g. 'MA-3m_baseline'
  actual_revenue   NUMERIC,
  forecast_revenue NUMERIC,
  ci95_lower       NUMERIC,
  ci95_upper       NUMERIC,
  wape_pct         NUMERIC,
  is_forecast      BOOL,
  generated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_analytics.pred_customer_segments` (
  customer_id         STRING NOT NULL,
  gender              STRING,
  age_band            STRING,
  recency_days        INT64,
  frequency           INT64,
  monetary_clv        NUMERIC,
  rfm_segment         STRING,
  kmeans_cluster      INT64,
  inactivity_prob_30d NUMERIC,
  clv_eb_shrunk       NUMERIC,
  generated_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_analytics.pred_discount_breakeven` (
  category               STRING,
  discount               NUMERIC,
  base_margin_pct        NUMERIC,
  net_margin_pct         NUMERIC,
  breakeven_lift_pct     NUMERIC,   -- Required volume lift d / (m0 - d)
  avg_profit_per_tx      NUMERIC,
  observed_transactions  INT64,
  generated_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

CREATE TABLE IF NOT EXISTS `<PROJECT_ID>.bi_analytics.pred_anomaly_flags` (
  transaction_id        STRING NOT NULL,
  transaction_date      DATE,
  store_id              STRING,
  region                STRING,
  category              STRING,
  total_sales           NUMERIC,
  profit                NUMERIC,
  is_pre_join_purchase  BOOL,
  is_negative_profit    BOOL,
  is_daily_iqr_spike    BOOL,
  is_isoforest_outlier  BOOL,
  isoforest_score       NUMERIC,
  anomaly_reason        STRING,
  generated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- Read-only IAM grants (no PII present in pred_* tables)
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.pred_sales_forecast`
  TO 'group:bi-analysts@example.com';
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.pred_sales_forecast`
  TO 'group:bi-executives@example.com';
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.pred_customer_segments`
  TO 'group:bi-analysts@example.com';
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.pred_discount_breakeven`
  TO 'group:bi-executives@example.com';
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.pred_discount_breakeven`
  TO 'group:bi-analysts@example.com';
GRANT `roles/bigquery.dataViewer`
  ON TABLE `<PROJECT_ID>.bi_analytics.pred_anomaly_flags`
  TO 'group:bi-analysts@example.com';
