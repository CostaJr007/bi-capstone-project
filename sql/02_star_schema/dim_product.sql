-- =============================================================================
-- dim_product.sql (Gold Layer - bi_analytics)
-- Purpose: Product dimension with category, sub_category, pricing, and base
--          profitability attributes.
-- =============================================================================

CREATE OR REPLACE TABLE `<PROJECT_ID>.bi_analytics.dim_product` AS
SELECT
  product_id,
  product_name,
  category,
  sub_category,
  unit_price,
  cost_price,
  unit_margin_before_discount,
  margin_pct_before_discount,
  is_profitable_at_15pct_disc
FROM `<PROJECT_ID>.bi_staging.stg_products`;
