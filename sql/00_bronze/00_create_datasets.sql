-- =============================================================================
-- 00_create_datasets.sql
-- Purpose: Initialize BigQuery Medallion Architecture datasets.
-- Layers:
--   - bi_raw       (Bronze): Immutable raw operational tables + ingestion meta
--   - bi_staging   (Silver): Cleaned, typed, deduplicated, flagged tables
--   - bi_analytics (Gold):   Star schema, KPI marts & authorized views
-- Replace <PROJECT_ID> and <LOCATION> (e.g., US or southamerica-east1).
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS `<PROJECT_ID>.bi_raw`
OPTIONS (
  location = 'US',
  description = 'Bronze layer: raw unmodified operational tables from retail_sales_dataset.xlsx'
);

CREATE SCHEMA IF NOT EXISTS `<PROJECT_ID>.bi_staging`
OPTIONS (
  location = 'US',
  description = 'Silver layer: standardized snake_case, typed, deduplicated, and quality-flagged tables'
);

CREATE SCHEMA IF NOT EXISTS `<PROJECT_ID>.bi_analytics`
OPTIONS (
  location = 'US',
  description = 'Gold layer: analytical star schema (dims, fact_sales), KPI marts, and RBAC/RLS views'
);
