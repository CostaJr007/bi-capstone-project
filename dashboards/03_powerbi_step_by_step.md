# Power BI Desktop — Step-by-Step Guide (Beginner Friendly)

This guide walks you through recreating [index.html](index.html) inside **Power BI Desktop** using the real project data and our custom Accenture-style theme ([accenture_theme.json](accenture_theme.json)).

---

## Step 1 — Load the Data (2 minutes)
1. Open **Power BI Desktop** → **Get data** → **Excel workbook**.
2. Select `data/raw/retail_sales_dataset.xlsx`.
3. Check all **4 sheets**: `Customers`, `Products`, `Stores`, `Transactions` → click **Load**.
4. *(Optional ML tab)* Click **Get data** → **Text/CSV** and load the 4 files from `data/gold_ml/`:
   - `pred_sales_forecast.csv`
   - `pred_customer_segments.csv`
   - `pred_discount_breakeven.csv`
   - `pred_anomaly_flags.csv`

---

## Step 2 — Apply Our Executive Theme (10 seconds)
1. Go to the **View** tab on the top ribbon.
2. Click the dropdown arrow under **Themes** → **Browse for themes**.
3. Select `dashboards/accenture_theme.json`.
   - Your report immediately adopts the `#F6F6F9` background, white rounded cards, `#A100FF` purple primary accent, `#0F766E` teal profit accent, and clean typography.

---

## Step 3 — Build the Star Schema (Model View)
1. Click the **Model view** icon on the left sidebar.
2. Create / verify these **One-to-Many (`1:*`)** relationships (single direction from dimension → fact):
   - `Customers[CustomerID]` → `Transactions[CustomerID]`
   - `Products[ProductID]` → `Transactions[ProductID]`
   - `Stores[StoreID]` → `Transactions[StoreID]`
3. **Create a Calendar table (`dim_date`)**: click **Modeling → New table** and paste:

```dax
dim_date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2023, 1, 1 ), DATE ( 2025, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "YearQuarter", YEAR ( [Date] ) & "-Q" & QUARTER ( [Date] ),
    "MonthNum", MONTH ( [Date] ),
    "MonthName", FORMAT ( [Date], "MMM" ),
    "YearMonth", FORMAT ( [Date], "YYYY-MM" ),
    "IsFullMonth", IF ( FORMAT ( [Date], "YYYY-MM" ) IN { "2023-09", "2025-09" }, FALSE (), TRUE () )
)
```
4. Connect `dim_date[Date]` (`1`) → `Transactions[Date]` (`*`).
5. Mark `dim_date` as a Date table: select `dim_date` → **Table tools → Mark as date table → Date**.

---

## Step 4 — Add Calculated Columns (Data View)
Select **`Customers`** → **New column**:
```dax
Age = DATEDIFF ( Customers[BirthDate], DATE ( 2025, 9, 9 ), YEAR )
```
```dax
AgeBand =
SWITCH (
    TRUE (),
    Customers[Age] < 25, "18-24",
    Customers[Age] < 35, "25-34",
    Customers[Age] < 45, "35-44",
    Customers[Age] < 55, "45-54",
    Customers[Age] < 65, "55-64",
    "65+"
)
```
```dax
FirstPurchaseDate =
CALCULATE ( MIN ( Transactions[Date] ), RELATEDTABLE ( Transactions ) )
```
```dax
CustomerTenureDays =
DATEDIFF ( Customers[FirstPurchaseDate], DATE ( 2025, 9, 9 ), DAY )
```

Select **`Transactions`** → **New column**:
```dax
IsPreJoinPurchase =
Transactions[Date] < RELATED ( Customers[JoinDate] )
```

---

## Step 5 — Add All Core KPI Measures (Copy & Paste)
Create a blank table (**Enter data → name it `_Measures`**) so all KPIs stay organized, then add each **New measure**:

```dax
Gross Revenue =
SUMX ( Transactions, Transactions[Quantity] * RELATED ( Products[UnitPrice] ) )

Net Revenue =
SUMX (
    Transactions,
    Transactions[Quantity] * RELATED ( Products[UnitPrice] ) * ( 1 - Transactions[Discount] )
)

Total Cost =
SUMX ( Transactions, Transactions[Quantity] * RELATED ( Products[CostPrice] ) )

Total Profit = [Net Revenue] - [Total Cost]

Total Discounts = [Gross Revenue] - [Net Revenue]

Profit Margin % = DIVIDE ( [Total Profit], [Net Revenue] )

Total Transactions = COUNTROWS ( Transactions )

Total Units = SUM ( Transactions[Quantity] )

AOV = DIVIDE ( [Net Revenue], [Total Transactions] )

Profit per Unit = DIVIDE ( [Total Profit], [Total Units] )

Active Customers = DISTINCTCOUNT ( Transactions[CustomerID] )

Avg Observed CLV = DIVIDE ( [Net Revenue], [Active Customers] )

Avg Revenue per Store = DIVIDE ( [Net Revenue], DISTINCTCOUNT ( Stores[StoreID] ) )

Repeat Customer Rate =
VAR CustOrders =
    ADDCOLUMNS ( VALUES ( Customers[CustomerID] ), "Orders", [Total Transactions] )
VAR RepeatCust = COUNTROWS ( FILTER ( CustOrders, [Orders] > 1 ) )
RETURN DIVIDE ( RepeatCust, COUNTROWS ( CustOrders ) )

Revenue (Full Months) =
CALCULATE ( [Net Revenue], dim_date[IsFullMonth] = TRUE () )

Profit (Full Months) =
CALCULATE ( [Total Profit], dim_date[IsFullMonth] = TRUE () )

YoY Comparable % =
VAR P1 =
    CALCULATE (
        [Net Revenue],
        DATESBETWEEN ( dim_date[Date], DATE ( 2023, 10, 1 ), DATE ( 2024, 8, 31 ) )
    )
VAR P2 =
    CALCULATE (
        [Net Revenue],
        DATESBETWEEN ( dim_date[Date], DATE ( 2024, 10, 1 ), DATE ( 2025, 8, 31 ) )
    )
RETURN DIVIDE ( P2 - P1, P1 )
```

*(Format `Profit Margin %`, `Repeat Customer Rate`, `YoY Comparable %` as Percentage with 1–2 decimals!)*

---

## Step 6 — Build the 5 Pages (Match `dashboards/index.html`)

### Page 1 — Executive Overview
- **Top row (5 Card visuals):** `Net Revenue`, `Total Profit`, `AOV`, `Total Discounts`, `Profit Margin %`.
- **Line chart (left):** X-axis = `dim_date[YearMonth]` (use drill-down hierarchy: `YearQuarter` → `YearMonth` → `Date`), Y-axis = `Revenue (Full Months)` and `Profit (Full Months)`.
- **Donut chart (right):** Legend = `Transactions[PaymentMethod]`, Values = `Net Revenue`. Format → Detail labels → **Category, percent of total**.
- **Clustered Column (bottom left):** X-axis = `Products[Category]`, Y-axis = `Net Revenue` and `Total Profit`.
- **Clustered Column (bottom right):** X-axis = `Transactions[Discount]`, Y-axis = `Profit Margin %`.
- **Slicers (top/left bar):** `dim_date[Date]` (between), `Stores[Region]`, `Stores[StoreName]`, `Products[Category]`, `Customers[Gender]`, `Customers[AgeBand]`.

### Page 2 — Products & Categories
- **Table 1 (Top 10 by Profit):** `ProductID`, `ProductName`, `Category`, `Net Revenue`, `Total Profit`, `Profit Margin %`. Apply **Visual filter → Top N → Top 10 by `Total Profit`**.
- **Table 2 (Bottom 10 by Profit):** Same columns, filter **Bottom 10 by `Total Profit`**.
- **Clustered Column:** X-axis = `Products[Category]`, Legend = `Transactions[Discount]`, Y-axis = `Profit Margin %`.

### Page 3 — Stores & Regions
- **Clustered Column:** X-axis = `Stores[Region]`, Y-axis = `Net Revenue` and `Avg Revenue per Store` *(highlights why East has 2 stores!)*.
- **Table:** `StoreID`, `StoreName`, `Region`, `Total Transactions`, `Net Revenue`, `Total Profit`, `AOV`.
- **Line chart:** X-axis = `dim_date[YearMonth]`, Legend = `Stores[StoreID]`, Y-axis = `Revenue (Full Months)`.

### Page 4 — Customers & Marketing
- **4 Card visuals:** `Avg Observed CLV`, `Repeat Customer Rate`, `Active Customers`, average of `Customers[CustomerTenureDays]`.
- **Clustered Column:** X-axis = `Customers[AgeBand]`, Legend = `Customers[Gender]`, Y-axis = `Net Revenue`.
- **Table (Top 10 Cities):** `Customers[City]`, `Active Customers`, `Net Revenue`, `Total Profit`, `AOV`.
- *(If ML CSV loaded)* **Bar chart:** `pred_customer_segments[rfm_segment]` vs count of `customer_id`; **Scatter:** `recency_days` (X) vs `monetary_clv` (Y), Legend = `kmeans_cluster`.

### Page 5 — Data Quality & Governance *(+ optional ML)*
- **Cards:** `Total Transactions`, count of `Transactions[IsPreJoinPurchase] = TRUE` (`996`), negative profit count (`0`).
- **Line chart** *(from `pred_sales_forecast.csv`)*: `period_month` vs `actual_revenue`, `forecast_revenue`, `ci95_lower`, `ci95_upper`.
- **Table** *(from `pred_discount_breakeven.csv`)*: `category`, `discount`, `base_margin_pct`, `net_margin_pct`, `breakeven_lift_pct`.

---

## Step 7 — Add Row-Level Security (RLS) in 1 Minute
1. Go to **Modeling → Manage roles → New role**:
   - `Manager_East`: Table `Stores` → DAX filter: `[Region] = "East"`
   - `Manager_West`: Table `Stores` → DAX filter: `[Region] = "West"`
   - `Manager_North`: Table `Stores` → DAX filter: `[Region] = "North"`
   - `Manager_South`: Table `Stores` → DAX filter: `[Region] = "South"`
   - `Category_Electronics`: Table `Products` → DAX filter: `[Category] = "Electronics"`
2. Click **Modeling → View as** to test each role live (exact same experience as our HTML simulator!).
