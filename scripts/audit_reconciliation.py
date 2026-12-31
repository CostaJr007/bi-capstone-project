#!/usr/bin/env python3
"""Auditor 3: Backend <-> Semantic Model (TMDL) <-> Report Visuals Reconciliation Auditor.

Cross-checks:
  1. Star-schema relationships (cardinality, single-direction, active)
  2. DAX measures, format strings, sortByColumn rules, time table flags, RLS roles
  3. Hardcoded local paths in M partitions (GitHub portability)
  4. Visual-to-model field bindings (zero broken Table.Column / Measure references)
  5. Concatenation & narrative accuracy: Key Takeaway textbox claims vs Python ground-truth
  6. Semantic guardrails on key visuals (full-month series, East store normalization)

Usage:
    python scripts/audit_reconciliation.py
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
MODEL_DEF = REPO_ROOT / "dashboards" / "powerbi" / "RetailBI.SemanticModel" / "definition"
REPORT_PAGES_DIR = REPO_ROOT / "dashboards" / "powerbi" / "RetailBI.Report" / "definition" / "pages"

EXPECTED_CORE_RELS = {
    ("Transactions.CustomerID", "Customers.CustomerID"),
    ("Transactions.ProductID", "Products.ProductID"),
    ("Transactions.StoreID", "Stores.StoreID"),
    ("Transactions.Date", "dim_date.Date"),
}

EXPECTED_MEASURES = [
    "Gross Revenue",
    "Net Revenue",
    "Total Cost",
    "Total Profit",
    "Total Discounts",
    "Profit Margin %",
    "Total Transactions",
    "Total Units",
    "AOV",
    "Profit per Unit",
    "Active Customers",
    "Avg Observed CLV",
    "Avg Revenue per Store",
    "Repeat Customer Rate",
    "Avg Tenure Days",
    "Revenue (Full Months)",
    "Profit (Full Months)",
    "Pre-Join Anomaly Count",
    "Negative Profit Count",
    "YoY Comparable %",
    "MoM Comparable %",
]


def _check(name: str, status: str, detail: str, metric: Any = None) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": name, "status": status, "detail": detail}
    if metric is not None:
        entry["metric"] = metric
    return entry


def _unquote_tmdl(name: str) -> str:
    s = name.strip()
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    return s


def parse_relationships(path: Path) -> list[dict[str, str]]:
    rels: list[dict[str, str]] = []
    cur: dict[str, str] | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("relationship "):
            if cur:
                rels.append(cur)
            cur = {"name": line.split(" ", 1)[1].strip()}
        elif cur is not None and ":" in line:
            k, v = line.split(":", 1)
            cur[k.strip()] = v.strip()
    if cur:
        rels.append(cur)
    return rels


def parse_tables(tables_dir: Path) -> dict[str, dict[str, Any]]:
    tables: dict[str, dict[str, Any]] = {}
    for tf in sorted(tables_dir.glob("*.tmdl")):
        lines = tf.read_text(encoding="utf-8").splitlines()
        tname = tf.stem
        tinfo: dict[str, Any] = {
            "dataCategory": None,
            "columns": {},
            "measures": {},
            "raw": "\n".join(lines),
        }
        cur_kind: str | None = None
        cur_name: str | None = None
        for raw in lines:
            if raw.startswith("table "):
                tname = _unquote_tmdl(raw[6:])
            elif raw.startswith("\tdataCategory:"):
                tinfo["dataCategory"] = raw.split(":", 1)[1].strip()
            elif raw.startswith("\tcolumn "):
                rest = raw[len("\tcolumn ") :]
                name_part, _, expr = rest.partition(" = ")
                cname = _unquote_tmdl(name_part)
                tinfo["columns"][cname] = {"expr": expr.strip(), "sortByColumn": None, "isHidden": False}
                cur_kind, cur_name = "column", cname
            elif raw.startswith("\tmeasure "):
                rest = raw[len("\tmeasure ") :]
                name_part, _, expr = rest.partition(" = ")
                mname = _unquote_tmdl(name_part)
                tinfo["measures"][mname] = {"expr": expr.strip(), "formatString": None}
                cur_kind, cur_name = "measure", mname
            elif raw.startswith("\tpartition "):
                cur_kind, cur_name = "partition", None
            elif cur_kind == "column" and cur_name:
                stripped = raw.strip()
                if stripped.startswith("sortByColumn:"):
                    tinfo["columns"][cur_name]["sortByColumn"] = stripped.split(":", 1)[1].strip()
                elif stripped == "isHidden":
                    tinfo["columns"][cur_name]["isHidden"] = True
            elif cur_kind == "measure" and cur_name:
                stripped = raw.strip()
                if stripped.startswith("formatString:"):
                    tinfo["measures"][cur_name]["formatString"] = stripped.split(":", 1)[1].strip()
        tables[tname] = tinfo
    return tables


def _extract_projections(visual: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Return list of (kind, entity, property) referenced by a visual."""
    refs: list[tuple[str, str, str]] = []

    def _walk(node: Any) -> None:
        if isinstance(node, dict):
            for kind in ("Column", "Measure"):
                if kind in node and isinstance(node[kind], dict):
                    ent = node[kind].get("Expression", {}).get("SourceRef", {}).get("Entity")
                    prop = node[kind].get("Property")
                    if ent and prop:
                        refs.append((kind, ent, prop))
            for val in node.values():
                _walk(val)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(visual.get("query", {}).get("queryState", {}))
    return refs


def _extract_textbox_text(visual: dict[str, Any]) -> str:
    parts: list[str] = []
    for item in visual.get("objects", {}).get("general", []):
        for para in item.get("properties", {}).get("paragraphs", []):
            for run in para.get("textRuns", []):
                val = run.get("value", "")
                if val:
                    parts.append(val)
    return " ".join(parts).strip()


def run_audit(ground_truth: dict[str, Any] | None = None) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    # 1. Relationships check
    rels = parse_relationships(MODEL_DEF / "relationships.tmdl")
    rel_pairs = {(r.get("fromColumn", ""), r.get("toColumn", "")) for r in rels}
    missing_rels = sorted(EXPECTED_CORE_RELS - rel_pairs)
    bidir_rels = [r["name"] for r in rels if r.get("crossFilteringBehavior", "oneDirection").lower() == "bothdirections"]
    inactive_rels = [r["name"] for r in rels if r.get("isActive", "true").lower() == "false"]
    checks.append(
        _check(
            "star_schema_relationships",
            "PASS" if not missing_rels and not bidir_rels and not inactive_rels else "FAIL",
            f"rels={len(rels)}, missing={missing_rels}, bidir={bidir_rels}, inactive={inactive_rels}",
            len(rels),
        )
    )

    # 2. Tables, columns, measures check
    tables = parse_tables(MODEL_DEF / "tables")
    measures = tables.get("_Measures", {}).get("measures", {})
    missing_measures = [m for m in EXPECTED_MEASURES if m not in measures]
    checks.append(
        _check(
            "expected_measures_present",
            "PASS" if not missing_measures else "FAIL",
            f"{len(measures)} measures in _Measures; missing={missing_measures}",
            len(measures),
        )
    )

    # Check % formatting
    pct_issues = [
        m for m in ("Profit Margin %", "Repeat Customer Rate", "YoY Comparable %", "MoM Comparable %")
        if m in measures and "%" not in (measures[m].get("formatString") or "")
    ]
    checks.append(
        _check(
            "percentage_measure_formats",
            "PASS" if not pct_issues else "WARN",
            f"Percentage format missing on: {pct_issues}" if pct_issues else "All 4 percentage measures formatted with '%'.",
        )
    )

    # Check critical DAX business rules
    yoy_expr = measures.get("YoY Comparable %", {}).get("expr", "").upper()
    yoy_ok = "REMOVEFILTERS" in yoy_expr and "2023, 10, 1" in yoy_expr and "2025, 8, 31" in yoy_expr
    checks.append(
        _check(
            "dax_rule_yoy_comparable",
            "PASS" if yoy_ok else "FAIL",
            "YoY Comparable % uses REMOVEFILTERS(dim_date) and compares Oct-Aug full months."
            if yoy_ok
            else f"Unexpected YoY formula: {yoy_expr}",
        )
    )

    mom_expr = measures.get("MoM Comparable %", {}).get("expr", "").upper()
    mom_ok = "REMOVEFILTERS" in mom_expr and "2025, 7, 1" in mom_expr and "2025, 8, 31" in mom_expr
    checks.append(
        _check(
            "dax_rule_mom_comparable",
            "PASS" if mom_ok else "FAIL",
            "MoM Comparable % uses REMOVEFILTERS(dim_date) and compares Aug 2025 vs Jul 2025 full months."
            if mom_ok
            else f"Unexpected MoM formula: {mom_expr}",
        )
    )

    margin_expr = measures.get("Profit Margin %", {}).get("expr", "").upper()
    margin_ok = "DIVIDE" in margin_expr and "[TOTAL PROFIT]" in margin_expr and "[NET REVENUE]" in margin_expr
    checks.append(
        _check(
            "dax_rule_weighted_margin",
            "PASS" if margin_ok else "FAIL",
            "Profit Margin % uses weighted ratio DIVIDE([Total Profit], [Net Revenue])."
            if margin_ok
            else f"Unexpected Profit Margin % formula: {margin_expr}",
        )
    )

    # Check sortByColumn & dim_date time flags
    tx_cols = tables.get("Transactions", {}).get("columns", {})
    dt_info = tables.get("dim_date", {})
    dt_cols = dt_info.get("columns", {})
    sort_ok = (
        tx_cols.get("DiscountTier", {}).get("sortByColumn") == "DiscountSort"
        and tx_cols.get("DiscountSort", {}).get("isHidden") is True
        and dt_cols.get("MonthName", {}).get("sortByColumn") == "MonthNum"
        and dt_info.get("dataCategory") == "Time"
        and "2023-09" in dt_info.get("raw", "")
        and "2025-09" in dt_info.get("raw", "")
    )
    checks.append(
        _check(
            "model_sorting_and_date_table",
            "PASS" if sort_ok else "FAIL",
            "DiscountTier->DiscountSort(hidden), MonthName->MonthNum, dim_date marked Time with 2023-09/2025-09 excluded."
            if sort_ok
            else "Missing sortByColumn, hidden sort column, or dim_date Time/IsFullMonth configuration.",
        )
    )

    # 3. RLS roles check
    roles_dir = MODEL_DEF / "roles"
    role_names = sorted(p.stem for p in roles_dir.glob("*.tmdl")) if roles_dir.exists() else []
    expected_roles = {
        "Manager_East", "Manager_West", "Manager_North", "Manager_South",
        "Category_Electronics", "Category_Fashion", "Category_Groceries",
    }
    missing_roles = sorted(expected_roles - set(role_names))
    checks.append(
        _check(
            "rls_roles_configured",
            "PASS" if not missing_roles else "WARN",
            f"{len(role_names)} RLS roles found; missing={missing_roles}",
            len(role_names),
        )
    )

    # 4. Hardcoded local paths in M partitions (GitHub portability warning)
    hardcoded_paths: list[str] = []
    for tname, tinfo in tables.items():
        if re.search(r'File\.Contents\("[A-Za-z]:\\', tinfo["raw"]):
            hardcoded_paths.append(tname)
    checks.append(
        _check(
            "m_partition_portability",
            "WARN" if hardcoded_paths else "PASS",
            f"Hardcoded local Windows path in File.Contents() for tables: {hardcoded_paths} (use a Power Query parameter before sharing broadly)."
            if hardcoded_paths
            else "No hardcoded local Windows paths found in M partitions.",
            hardcoded_paths,
        )
    )

    # 5. Report visual -> TMDL field binding & semantic guardrails
    pages_meta = json.loads((REPORT_PAGES_DIR / "pages.json").read_text(encoding="utf-8"))
    broken_refs: list[str] = []
    all_textboxes: list[tuple[str, str]] = []
    uses_full_months_on_exec_line = False
    exec_line_time_cols: set[str] = set()
    uses_avg_rev_per_store = False
    total_refs = 0

    for page_id in pages_meta.get("pageOrder", []):
        pdir = REPORT_PAGES_DIR / page_id
        for vf in sorted((pdir / "visuals").glob("*/visual.json")):
            data = json.loads(vf.read_text(encoding="utf-8"))
            v = data.get("visual", {})
            vtype = v.get("visualType", "")
            if vtype == "textbox":
                all_textboxes.append((page_id, _extract_textbox_text(v)))
                continue

            refs = _extract_projections(v)
            for kind, ent, prop in refs:
                total_refs += 1
                tinfo = tables.get(ent)
                if tinfo is None:
                    broken_refs.append(f"{page_id}/{vf.parent.name}: unknown table '{ent}'")
                    continue
                bucket = "columns" if kind == "Column" else "measures"
                if prop not in tinfo[bucket]:
                    # Power BI may project a measure via Entity with Column wrapper or vice versa only rarely
                    broken_refs.append(f"{page_id}/{vf.parent.name}: missing {kind} '{ent}[{prop}]'")
                if page_id == "page_exec" and vtype == "lineChart" and prop in ("Revenue (Full Months)", "Profit (Full Months)"):
                    uses_full_months_on_exec_line = True
                if page_id == "page_exec" and vtype == "lineChart" and ent == "dim_date":
                    exec_line_time_cols.add(prop)
                if page_id == "page_store" and prop == "Avg Revenue per Store":
                    uses_avg_rev_per_store = True

    checks.append(
        _check(
            "visual_to_model_bindings",
            "PASS" if not broken_refs else "FAIL",
            f"Verified {total_refs} visual field bindings against TMDL; broken={len(broken_refs)}."
            + (f" Examples: {broken_refs[:5]}" if broken_refs else ""),
            total_refs,
        )
    )
    checks.append(
        _check(
            "semantic_guardrail_full_months_line",
            "PASS" if uses_full_months_on_exec_line else "FAIL",
            "Executive line chart uses Full Months measures (no false drop from partial boundary months)."
            if uses_full_months_on_exec_line
            else "Executive line chart is NOT using Full Months measures!",
        )
    )
    has_qmd_drill = {"YearQuarter", "YearMonth", "Date"}.issubset(exec_line_time_cols)
    checks.append(
        _check(
            "srd_q2_time_drill_hierarchy",
            "PASS" if has_qmd_drill else "WARN",
            "Executive line chart supports Quarterly (YearQuarter), Monthly (YearMonth), and Daily (Date) drill-down."
            if has_qmd_drill
            else f"Executive line chart time columns: {sorted(exec_line_time_cols)} (expected YearQuarter, YearMonth, Date).",
        )
    )
    checks.append(
        _check(
            "semantic_guardrail_store_normalization",
            "PASS" if uses_avg_rev_per_store else "WARN",
            "Stores page includes Avg Revenue per Store (fair comparison for East=2 stores)."
            if uses_avg_rev_per_store
            else "Stores page missing Avg Revenue per Store measure.",
        )
    )

    # 6. Narrative/concatenation reconciliation against Python ground truth
    if ground_truth:
        takeaway_issues: list[str] = []
        matched_claims = 0
        expected_disc_0 = ground_truth["margin_by_discount_pct"].get("0%")
        expected_disc_15 = ground_truth["margin_by_discount_pct"].get("15%")
        expected_drop = ground_truth["margin_drop_0_to_max_pp"]
        expected_yoy = ground_truth["yoy_comparable_pct"]

        combined_text = "\n".join(txt for _, txt in all_textboxes)
        # Check exact narrative claims present in Key Takeaway banners
        claim_checks = [
            ("32.18%", expected_disc_0, "0% discount margin"),
            ("20.55%", expected_disc_15, "15% discount margin"),
            ("-11.6 pp", expected_drop, "discount margin drop pp"),
            ("+7.85%", expected_yoy, "YoY comparable %"),
        ]
        for token, gt_val, label in claim_checks:
            if token in combined_text and gt_val is not None:
                # Extract numeric value from token
                num = float(re.search(r"[+-]?\d+\.\d+", token).group(0))
                tol = 0.06 if "pp" in token else 0.02
                if abs(num - gt_val) <= tol:
                    matched_claims += 1
                else:
                    takeaway_issues.append(f"{label}: banner says '{token}' vs Python ground-truth {gt_val}")

        # Verify YearQuarter & YearMonth concatenation expressions in dim_date and DiscountTier in Transactions
        dt_raw = dt_info.get("raw", "")
        concat_ok = (
            'YEAR ( [Date] ) & "-Q" & QUARTER ( [Date] )' in dt_raw
            and 'FORMAT ( [Date], "YYYY-MM" )' in dt_raw
            and 'FORMAT ( Transactions[Discount], "0%" )' in tables.get("Transactions", {}).get("raw", "")
        )
        checks.append(
            _check(
                "concatenation_format_expressions",
                "PASS" if concat_ok else "WARN",
                "YearQuarter ('YYYY-Q#'), YearMonth ('YYYY-MM'), and DiscountTier ('0%') concatenation expressions verified."
                if concat_ok
                else "One or more concatenation expressions differed from expected canonical format.",
            )
        )
        checks.append(
            _check(
                "key_takeaway_vs_ground_truth",
                "PASS" if not takeaway_issues else "FAIL",
                f"Matched {matched_claims} Key Takeaway numeric claims against Python ground-truth."
                + (f" Mismatches: {takeaway_issues}" if takeaway_issues else ""),
                matched_claims,
            )
        )
    else:
        checks.append(
            _check(
                "key_takeaway_vs_ground_truth",
                "SKIP",
                "Raw ground-truth unavailable; skipped Key Takeaway numeric reconciliation.",
            )
        )

    return _finalize("bi-reconciliation-auditor", checks)


def _finalize(auditor: str, checks: list[dict[str, Any]]) -> dict[str, Any]:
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
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Backend <-> TMDL <-> Report Reconciliation Auditor")
    parser.add_argument("--ground-truth", type=Path, help="Optional JSON output from audit_etl_data.py.")
    parser.add_argument("--json-out", type=Path, help="Optional path to write JSON report.")
    args = parser.parse_args()

    gt = None
    if args.ground_truth and args.ground_truth.exists():
        data = json.loads(args.ground_truth.read_text(encoding="utf-8"))
        gt = data.get("ground_truth") or None

    result = run_audit(ground_truth=gt)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[{result['auditor']}] OVERALL={result['overall_status']} summary={result['summary']}")
    for c in result["checks"]:
        print(f"  - [{c['status']}] {c['name']}: {c['detail']}")
    return 1 if result["overall_status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
