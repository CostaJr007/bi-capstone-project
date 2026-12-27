-- =============================================================================
-- stg_products.sql (Silver Layer - bi_staging)
-- Purpose: Standardize product catalog, cast monetary values to NUMERIC,
--          deduplicate PK, and pre-compute base margins & discount safety flag.
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_staging.stg_products` AS
WITH cleaned AS (
  SELECT
    TRIM(UPPER(ProductID))    AS product_id,
    TRIM(ProductName)         AS product_name,
    INITCAP(TRIM(Category))   AS category,
    INITCAP(TRIM(SubCategory)) AS sub_category,
    ROUND(CAST(UnitPrice AS NUMERIC), 2) AS unit_price,
    ROUND(CAST(CostPrice AS NUMERIC), 2) AS cost_price,
    ingested_at
  FROM `<PROJECT_ID>.bi_raw.raw_products`
  WHERE ProductID IS NOT NULL
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY TRIM(UPPER(ProductID))
    ORDER BY ingested_at DESC
  ) = 1
)
SELECT
  product_id,
  product_name,
  category,
  sub_category,
  unit_price,
  cost_price,
  ROUND(unit_price - cost_price, 2) AS unit_margin_before_discount,
  ROUND(SAFE_DIVIDE(unit_price - cost_price, unit_price), 4) AS margin_pct_before_discount,
  (unit_price * 0.85) >= cost_price AS is_profitable_at_15pct_disc,
  ingested_at
FROM cleaned;
