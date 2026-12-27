-- =============================================================================
-- dim_store.sql (Gold Layer - bi_analytics)
-- Purpose: Store dimension with region and stores_in_region for fair regional
--          comparisons (East has 2 stores; North/South/West have 1 each).
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.dim_store` AS
SELECT
  store_id,
  store_name,
  city,
  region,
  stores_in_region
FROM `<PROJECT_ID>.bi_staging.stg_stores`;
