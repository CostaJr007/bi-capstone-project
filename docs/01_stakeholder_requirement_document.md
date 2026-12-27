# 1.1 Stakeholder Requirement Document (SRD)

**Project:** Enterprise Business Intelligence Solution — National Retail Chain  
**Role:** Lead Business Intelligence (BI) Analyst  
**Phase:** Part 1 — Business Documentation  
**Status:** Refined after data profiling

---

## 1. Business Scenario

A national retail chain wants to improve sales performance, understand customer behavior, and optimize product and store strategies.

### Provided Source Tables (`retail_sales_dataset.xlsx`)
| Table | Rows | Key | Description (verified via data profiling) |
| :--- | ---: | :--- | :--- |
| `Customers` | 200 | `CustomerID` | Customer profile and demographics (`FirstName`, `LastName`, `Gender`, `BirthDate`, `City`, `JoinDate`) |
| `Products` | 50 | `ProductID` | Product catalog (`ProductName`, `Category`, `SubCategory`, `UnitPrice`, `CostPrice`) |
| `Stores` | 5 | `StoreID` | Store locations (`StoreName`, `City`, `Region` — note: `East` has 2 stores; `North`/`South`/`West` have 1 each) |
| `Transactions` | 5,000 | `TransactionID` | Sales transactions (`Date`, `CustomerID`, `ProductID`, `StoreID`, `Quantity`, `Discount`, `PaymentMethod`) |

---

## 2. Key Stakeholders

| Stakeholder Role | Business Focus and Objectives |
| :--- | :--- |
| **Chief Revenue Officer (CRO)** | Revenue insights, profitability, and discount impact. |
| **Head of Marketing** | Customer segmentation, demographics, and campaign targeting. |
| **Regional Store Managers** | Store performance comparisons. |
| **Product Category Managers** | Product profitability and category trends. |
| **BI Director** | Scalable, repeatable BI solution. |

---

## 3. Critical Stakeholder Business Questions

1. Which **products and categories** drive the most revenue and profit?
2. What are the **sales trends** over time (daily, monthly, quarterly)?
3. Which **stores or regions** perform best?
4. How do **customer demographics** (age, gender, city) influence sales?
5. How do **discounts** affect revenue and profit?
6. What is the **average order value (AOV)**, **customer lifetime value (CLV)**, and **repeat purchase behavior**?
7. Which **payment methods** are most used?

---

## 4. Assumptions & Data Profiling Notes
- **Granularity & Date Range:** One row per line-item transaction; `2023-09-10` to `2025-09-09` (729 distinct dates; **2023 and 2025 are partial years** — YoY comparisons must align equivalent periods).
- **Currency:** Not specified in source file; confirm reporting currency before executive sign-off.
- **Returns/Refunds & Nulls:** `0` nulls, `0` negative quantities/prices, and `0` negative-profit transactions even at 15% discount. No explicit returns table is present.
- **Data Quality Anomalies Flagged:**
  - `996` transactions (`19.9%`) have `Date < Customer.JoinDate` (synthetic data artifact — flagged as `is_pre_join_purchase` in Silver layer).
  - `1` homonym pair (`FirstName` + `LastName` match, distinct `BirthDate` and `CustomerID`).
  - Region `East` contains `2` stores (`S002`, `S005`), so regional totals should be compared both in total and per store.
- **Approval:** Confirm stakeholder sign-off before executing Part 2 (ETL Pipeline in BigQuery).
