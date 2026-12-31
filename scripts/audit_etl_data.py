#!/usr/bin/env python3
"""Auditor 1: ETL & Data Quality Auditor (pure Python stdlib).

Validates raw CSV sources (when present), Gold ML CSV outputs, SQL assertion
coverage, and computes deterministic ground-truth BI KPIs used by the
reconciliation auditor.

Usage:
    python scripts/audit_etl_data.py
    python scripts/audit_etl_data.py --require-raw
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"
GOLD_ML_DIR = REPO_ROOT / "data" / "gold_ml"
SQL_ASSERTIONS = REPO_ROOT / "sql" / "03_quality_checks" / "01_data_quality_assertions.sql"

PARTIAL_MONTHS = {"2023-09", "2025-09"}
REFERENCE_DATE = date(2025, 9, 9)


def _check(name: str, status: str, detail: str, metric: Any = None) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": name, "status": status, "detail": detail}
    if metric is not None:
        entry["metric"] = metric
    return entry


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = list(reader.fieldnames or [])
        rows = list(reader)
    return headers, rows


def _parse_date(val: str) -> date:
    return date.fromisoformat(val.strip()[:10])


def _bad_headers(headers: list[str]) -> list[str]:
    bad: list[str] = []
    for h in headers:
        s = (h or "").strip()
        if not s or (s.lower().startswith("column") and s[6:].isdigit()) or s.lower().startswith("unnamed:"):
            bad.append(h)
    return bad


def run_audit(require_raw: bool = False) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    ground_truth: dict[str, Any] = {}

    # 1. SQL assertions artifact check
    if SQL_ASSERTIONS.exists():
        sql_text = SQL_ASSERTIONS.read_text(encoding="utf-8")
        assert_count = sql_text.upper().count("ASSERT ")
        checks.append(
            _check(
                "sql_assertions_present",
                "PASS" if assert_count >= 5 else "WARN",
                f"{SQL_ASSERTIONS.relative_to(REPO_ROOT)} contains {assert_count} ASSERT checks.",
                assert_count,
            )
        )
    else:
        checks.append(_check("sql_assertions_present", "FAIL", "Missing sql/03_quality_checks/01_data_quality_assertions.sql."))

    # 2. Gold ML CSV outputs (tracked in Git)
    expected_ml = {
        "pred_sales_forecast.csv": ["period_month", "actual_revenue", "forecast_revenue", "ci95_lower", "ci95_upper"],
        "pred_customer_segments.csv": ["customer_id", "recency_days", "frequency", "monetary_clv", "rfm_segment", "kmeans_cluster"],
        "pred_discount_breakeven.csv": ["category", "discount", "base_margin_pct", "net_margin_pct", "breakeven_lift_pct"],
    }
    for fname, req_cols in expected_ml.items():
        fpath = GOLD_ML_DIR / fname
        if not fpath.exists():
            checks.append(_check(f"gold_ml:{fname}", "FAIL", f"Missing Gold ML file: {fname}"))
            continue
        headers, rows = _read_csv(fpath)
        bad_h = _bad_headers(headers)
        missing_c = [c for c in req_cols if c not in headers]
        if bad_h or missing_c or not rows:
            checks.append(
                _check(
                    f"gold_ml:{fname}",
                    "FAIL",
                    f"rows={len(rows)}, bad_headers={bad_h}, missing_cols={missing_c}",
                )
            )
        else:
            checks.append(
                _check(
                    f"gold_ml:{fname}",
                    "PASS",
                    f"Valid schema with {len(rows)} rows and {len(headers)} columns.",
                    len(rows),
                )
            )

    # 3. Raw CSV checks (may be gitignored on CI)
    required_raw = {
        "customers.csv": ["CustomerID", "FirstName", "LastName", "Gender", "BirthDate", "City", "JoinDate"],
        "products.csv": ["ProductID", "ProductName", "Category", "SubCategory", "UnitPrice", "CostPrice"],
        "stores.csv": ["StoreID", "StoreName", "Region", "City"],
        "transactions.csv": ["TransactionID", "Date", "CustomerID", "ProductID", "StoreID", "Quantity", "Discount", "PaymentMethod"],
    }
    missing_raw = [k for k in required_raw if not (RAW_DIR / k).exists()]
    if missing_raw:
        status = "FAIL" if require_raw else "SKIP"
        checks.append(
            _check(
                "raw_sources_available",
                status,
                f"Raw CSVs missing (gitignored by design): {missing_raw}. Use --require-raw locally to enforce.",
            )
        )
        return _finalize("bi-etl-auditor", checks, ground_truth)

    tables: dict[str, list[dict[str, str]]] = {}
    for fname, req_cols in required_raw.items():
        headers, rows = _read_csv(RAW_DIR / fname)
        bad_h = _bad_headers(headers)
        missing_c = [c for c in req_cols if c not in headers]
        extra_c = [c for c in headers if c not in req_cols]
        if bad_h or missing_c:
            checks.append(
                _check(
                    f"raw_schema:{fname}",
                    "FAIL",
                    f"bad_headers={bad_h}, missing_cols={missing_c}",
                )
            )
            return _finalize("bi-etl-auditor", checks, ground_truth)
        if extra_c:
            checks.append(
                _check(
                    f"raw_schema:{fname}",
                    "WARN",
                    f"Extra unexpected columns found: {extra_c} ({len(rows)} rows).",
                    len(rows),
                )
            )
        else:
            checks.append(
                _check(
                    f"raw_schema:{fname}",
                    "PASS",
                    f"Clean schema ({len(headers)} cols, {len(rows)} rows).",
                    len(rows),
                )
            )
        tables[fname] = rows

    customers = tables["customers.csv"]
    products = tables["products.csv"]
    stores = tables["stores.csv"]
    txs = tables["transactions.csv"]

    # Primary key uniqueness & non-null checks
    for label, rows, pk in [
        ("customers", customers, "CustomerID"),
        ("products", products, "ProductID"),
        ("stores", stores, "StoreID"),
        ("transactions", txs, "TransactionID"),
    ]:
        ids = [r[pk].strip() for r in rows]
        nulls = sum(1 for i in ids if not i)
        dups = len(ids) - len(set(ids))
        ok = nulls == 0 and dups == 0
        checks.append(
            _check(
                f"pk_unique:{label}.{pk}",
                "PASS" if ok else "FAIL",
                f"rows={len(ids)}, unique={len(set(ids))}, nulls={nulls}, duplicates={dups}",
                {"rows": len(ids), "nulls": nulls, "duplicates": dups},
            )
        )

    cust_map = {r["CustomerID"].strip(): r for r in customers}
    prod_map = {r["ProductID"].strip(): r for r in products}
    store_map = {r["StoreID"].strip(): r for r in stores}

    # Referential integrity
    orphan_cust = sum(1 for r in txs if r["CustomerID"].strip() not in cust_map)
    orphan_prod = sum(1 for r in txs if r["ProductID"].strip() not in prod_map)
    orphan_store = sum(1 for r in txs if r["StoreID"].strip() not in store_map)
    for dim_name, cnt in [("customer", orphan_cust), ("product", orphan_prod), ("store", orphan_store)]:
        checks.append(
            _check(
                f"referential_integrity:tx->{dim_name}",
                "PASS" if cnt == 0 else "FAIL",
                f"{cnt} orphan Transaction rows referencing missing {dim_name} ID.",
                cnt,
            )
        )

    # Numeric domain, anomalies & ground-truth KPI computation
    invalid_numeric = 0
    gross_rev = 0.0
    net_rev = 0.0
    total_cost = 0.0
    total_profit = 0.0
    total_units = 0
    pre_join_count = 0
    negative_profit_count = 0
    tx_dates: list[date] = []
    p1_rev = 0.0  # 2023-10-01 .. 2024-08-31
    p2_rev = 0.0  # 2024-10-01 .. 2025-08-31
    full_month_rev = 0.0
    full_month_profit = 0.0
    mom_prev_rev = 0.0  # 2025-07
    mom_curr_rev = 0.0  # 2025-08

    rev_by_cat: dict[str, float] = defaultdict(float)
    profit_by_cat: dict[str, float] = defaultdict(float)
    rev_by_pay: dict[str, float] = defaultdict(float)
    rev_by_region: dict[str, float] = defaultdict(float)
    rev_by_discount: dict[str, float] = defaultdict(float)
    profit_by_discount: dict[str, float] = defaultdict(float)
    units_by_discount: dict[str, int] = defaultdict(int)
    tx_count_by_discount: dict[str, int] = defaultdict(int)
    orders_by_cust: Counter[str] = Counter()
    months_seen: Counter[str] = Counter()

    for r in txs:
        p = prod_map[r["ProductID"].strip()]
        c = cust_map[r["CustomerID"].strip()]
        s = store_map[r["StoreID"].strip()]

        tx_d = _parse_date(r["Date"])
        join_d = _parse_date(c["JoinDate"])
        qty = int(float(r["Quantity"]))
        disc = float(r["Discount"])
        unit_price = float(p["UnitPrice"])
        cost_price = float(p["CostPrice"])

        if qty <= 0 or unit_price <= 0 or cost_price < 0 or disc < 0 or disc >= 1:
            invalid_numeric += 1

        gross = qty * unit_price
        net = gross * (1.0 - disc)
        cost = qty * cost_price
        prof = net - cost

        gross_rev += gross
        net_rev += net
        total_cost += cost
        total_profit += prof
        total_units += qty
        tx_dates.append(tx_d)

        ym = tx_d.strftime("%Y-%m")
        months_seen[ym] += 1
        if ym not in PARTIAL_MONTHS:
            full_month_rev += net
            full_month_profit += prof

        if date(2023, 10, 1) <= tx_d <= date(2024, 8, 31):
            p1_rev += net
        if date(2024, 10, 1) <= tx_d <= date(2025, 8, 31):
            p2_rev += net
        if date(2025, 7, 1) <= tx_d <= date(2025, 7, 31):
            mom_prev_rev += net
        if date(2025, 8, 1) <= tx_d <= date(2025, 8, 31):
            mom_curr_rev += net

        if tx_d < join_d:
            pre_join_count += 1
        if prof < 0:
            negative_profit_count += 1

        cat = p["Category"].strip()
        pay = r["PaymentMethod"].strip()
        reg = s["Region"].strip()
        tier = f"{round(disc * 100)}%"

        rev_by_cat[cat] += net
        profit_by_cat[cat] += prof
        rev_by_pay[pay] += net
        rev_by_region[reg] += net
        rev_by_discount[tier] += net
        profit_by_discount[tier] += prof
        units_by_discount[tier] += qty
        tx_count_by_discount[tier] += 1
        orders_by_cust[r["CustomerID"].strip()] += 1

    checks.append(
        _check(
            "numeric_domain_validity",
            "PASS" if invalid_numeric == 0 else "FAIL",
            f"{invalid_numeric} rows outside valid numeric bounds (qty>0, price>0, cost>=0, 0<=disc<1).",
            invalid_numeric,
        )
    )

    # Check partial months exist and document them
    partial_counts = {m: months_seen.get(m, 0) for m in sorted(PARTIAL_MONTHS)}
    checks.append(
        _check(
            "partial_months_flagged",
            "PASS",
            f"Partial boundary months confirmed: {partial_counts} (excluded from YoY & Full-Month visuals).",
            partial_counts,
        )
    )

    # Check pre-join anomaly count (expected known data quality finding)
    checks.append(
        _check(
            "anomaly_pre_join_purchases",
            "WARN" if pre_join_count > 0 else "PASS",
            f"{pre_join_count} transactions occurred before customer JoinDate (surfaced on Page 5 Data Quality).",
            pre_join_count,
        )
    )
    checks.append(
        _check(
            "anomaly_negative_profit",
            "PASS" if negative_profit_count == 0 else "WARN",
            f"{negative_profit_count} transactions with negative profit.",
            negative_profit_count,
        )
    )

    # Stores per region
    stores_by_region: dict[str, int] = Counter(s["Region"].strip() for s in stores)
    checks.append(
        _check(
            "regional_store_balance",
            "PASS",
            f"Stores per region: {dict(sorted(stores_by_region.items()))} (normalizing East with 2 stores is required).",
            dict(sorted(stores_by_region.items())),
        )
    )

    # Homonym check in customers
    full_names = Counter(f"{c['FirstName'].strip()} {c['LastName'].strip()}" for c in customers)
    homonyms = sum(cnt for cnt in full_names.values() if cnt > 1)
    checks.append(
        _check(
            "customer_homonyms_info",
            "PASS",
            f"{homonyms} customer rows share a First+Last name (must always key by CustomerID, never name).",
            homonyms,
        )
    )

    # Build ground-truth dictionary
    active_customers = len(orders_by_cust)
    repeat_customers = sum(1 for v in orders_by_cust.values() if v > 1)
    margin_by_discount = {
        t: round((profit_by_discount[t] / rev_by_discount[t]) * 100, 2)
        for t in sorted(rev_by_discount, key=lambda x: int(x[:-1]))
    }
    sorted_tiers = sorted(rev_by_discount, key=lambda x: int(x[:-1]))
    margin_drop_pp = round(margin_by_discount[sorted_tiers[-1]] - margin_by_discount[sorted_tiers[0]], 2)
    yoy_pct = round(((p2_rev - p1_rev) / p1_rev) * 100, 2) if p1_rev else None
    mom_pct = round(((mom_curr_rev - mom_prev_rev) / mom_prev_rev) * 100, 2) if mom_prev_rev else None

    ground_truth = {
        "total_transactions": len(txs),
        "total_units": total_units,
        "date_min": min(tx_dates).isoformat(),
        "date_max": max(tx_dates).isoformat(),
        "reference_date": REFERENCE_DATE.isoformat(),
        "gross_revenue": round(gross_rev, 2),
        "net_revenue": round(net_rev, 2),
        "total_cost": round(total_cost, 2),
        "total_profit": round(total_profit, 2),
        "total_discounts": round(gross_rev - net_rev, 2),
        "profit_margin_pct": round((total_profit / net_rev) * 100, 2),
        "aov": round(net_rev / len(txs), 2),
        "profit_per_unit": round(total_profit / total_units, 2),
        "active_customers": active_customers,
        "avg_observed_clv": round(net_rev / active_customers, 2),
        "repeat_customer_rate_pct": round((repeat_customers / active_customers) * 100, 1),
        "yoy_comparable_pct": yoy_pct,
        "mom_comparable_pct": mom_pct,
        "full_month_revenue": round(full_month_rev, 2),
        "full_month_profit": round(full_month_profit, 2),
        "pre_join_anomaly_count": pre_join_count,
        "negative_profit_count": negative_profit_count,
        "homonym_customer_rows": homonyms,
        "stores_by_region": dict(sorted(stores_by_region.items())),
        "revenue_by_category": {k: round(v, 2) for k, v in sorted(rev_by_cat.items())},
        "profit_by_category": {k: round(v, 2) for k, v in sorted(profit_by_cat.items())},
        "revenue_by_payment": {k: round(v, 2) for k, v in sorted(rev_by_pay.items())},
        "payment_share_pct": {k: round((v / net_rev) * 100, 2) for k, v in sorted(rev_by_pay.items())},
        "revenue_by_region": {k: round(v, 2) for k, v in sorted(rev_by_region.items())},
        "avg_revenue_per_store_by_region": {
            k: round(v / stores_by_region[k], 2) for k, v in sorted(rev_by_region.items())
        },
        "margin_by_discount_pct": margin_by_discount,
        "margin_drop_0_to_max_pp": margin_drop_pp,
        "tx_count_by_discount": {t: tx_count_by_discount[t] for t in sorted_tiers},
        "units_by_discount": {t: units_by_discount[t] for t in sorted_tiers},
        "partial_month_tx_counts": partial_counts,
    }

    # Check sum-of-parts == total
    for label, mapping in [
        ("category", rev_by_cat),
        ("payment_method", rev_by_pay),
        ("region", rev_by_region),
        ("discount_tier", rev_by_discount),
    ]:
        diff = abs(sum(mapping.values()) - net_rev)
        checks.append(
            _check(
                f"sum_of_parts:{label}",
                "PASS" if diff < 0.01 else "FAIL",
                f"Sum of {label} Net Revenue diff vs total = {diff:.6f}",
                round(diff, 6),
            )
        )

    return _finalize("bi-etl-auditor", checks, ground_truth)


def _finalize(auditor: str, checks: list[dict[str, Any]], ground_truth: dict[str, Any]) -> dict[str, Any]:
    counts = Counter(c["status"] for c in checks)
    overall = "FAIL" if counts["FAIL"] > 0 else ("WARN" if counts["WARN"] > 0 else "PASS")
    return {
        "auditor": auditor,
        "overall_status": overall,
        "summary": {
            "PASS": counts["PASS"],
            "WARN": counts["WARN"],
            "FAIL": counts["FAIL"],
            "SKIP": counts["SKIP"],
        },
        "checks": checks,
        "ground_truth": ground_truth,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ETL & Data Quality Auditor")
    parser.add_argument("--require-raw", action="store_true", help="Fail if gitignored data/raw CSVs are missing.")
    parser.add_argument("--json-out", type=Path, help="Optional path to write JSON report.")
    args = parser.parse_args()

    result = run_audit(require_raw=args.require_raw)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[{result['auditor']}] OVERALL={result['overall_status']} summary={result['summary']}")
    for c in result["checks"]:
        print(f"  - [{c['status']}] {c['name']}: {c['detail']}")
    return 1 if result["overall_status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
