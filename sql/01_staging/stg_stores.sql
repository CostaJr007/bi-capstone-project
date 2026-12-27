-- =============================================================================
-- stg_stores.sql (Silver Layer - bi_staging)
-- Purpose: Standardize store attributes, deduplicate PK, and annotate
--          stores_in_region (East has 2 stores; North/South/West have 1 each).
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_staging.stg_stores` AS
WITH cleaned AS (
  SELECT
    TRIM(UPPER(StoreID))  AS store_id,
    TRIM(StoreName)       AS store_name,
    INITCAP(TRIM(City))   AS city,
    INITCAP(TRIM(Region)) AS region,
    ingested_at
  FROM `<PROJECT_ID>.bi_raw.raw_stores`
  WHERE StoreID IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRIM(UPPER(StoreID))
    ORDER BY ingested_at DESC
  ) = 1
)
SELECT
  store_id,
  store_name,
  city,
  region,
  COUNT(*) OVER (PARTITION BY region) AS stores_in_region,
  ingested_at
FROM cleaned;
