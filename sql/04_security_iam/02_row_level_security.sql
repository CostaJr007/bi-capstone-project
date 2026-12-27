-- =============================================================================
-- 02_row_level_security.sql (BigQuery Row-Level Security - RLS)
-- Purpose: Enforce row-scoped access on bi_analytics.fact_sales so:
--            - Regional Store Managers see ONLY their assigned region
--            - Product Category Managers see ONLY their assigned category
--            - Analysts & Executives retain full non-PII analytical visibility
-- Replace placeholder group emails with your organization's IAM groups.
-- =============================================================================

-- Full access policy for BI Director, Executives, and Analysts
CREATE OR REPLACE ROW ACCESS POLICY rls_full_access
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO (
  'group:bi-executives@example.com',
  'group:bi-analysts@example.com'
)
FILTER USING (TRUE);

-- Regional Store Managers (scoped by region)
CREATE OR REPLACE ROW ACCESS POLICY rls_region_north
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-region-north@example.com')
FILTER USING (region = 'North');

CREATE OR REPLACE ROW ACCESS POLICY rls_region_south
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-region-south@example.com')
FILTER USING (region = 'South');

CREATE OR REPLACE ROW ACCESS POLICY rls_region_east
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-region-east@example.com')
FILTER USING (region = 'East');

CREATE OR REPLACE ROW ACCESS POLICY rls_region_west
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-region-west@example.com')
FILTER USING (region = 'West');

-- Product Category Managers (scoped by category)
CREATE OR REPLACE ROW ACCESS POLICY rls_category_electronics
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-cat-electronics@example.com')
FILTER USING (category = 'Electronics');

CREATE OR REPLACE ROW ACCESS POLICY rls_category_fashion
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-cat-fashion@example.com')
FILTER USING (category = 'Fashion');

CREATE OR REPLACE ROW ACCESS POLICY rls_category_groceries
ON `<PROJECT_ID>.bi_analytics.fact_sales`
GRANT TO ('group:mgr-cat-groceries@example.com')
FILTER USING (category = 'Groceries');
