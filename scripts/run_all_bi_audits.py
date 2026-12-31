#!/usr/bin/env python3
"""Run all 3 independent BI auditors and emit consolidated JSON + Markdown reports.

Auditors:
  1. bi-etl-auditor            (scripts/audit_etl_data.py)
  2. bi-design-auditor         (scripts/audit_bi_design.py)
  3. bi-reconciliation-auditor (scripts/audit_reconciliation.py)

Usage:
    python scripts/run_all_bi_audits.py
    python scripts/run_all_bi_audits.py --require-raw
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Ensure scripts/ is importable when run from repo root
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_bi_design  # noqa: E402
import audit_etl_data  # noqa: E402
import audit_reconciliation  # noqa: E402

REPO_ROOT = SCRIPTS_DIR.parent
OUT_DIR = REPO_ROOT / "reports" / "audit"


def _render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# BI AI Audit Harness — Consolidated Report",
        "",
        f"- **Generated (UTC):** `{report['generated_at_utc']}`",
        f"- **Overall Status:** **`{report['overall_status']}`**",
        "",
        "## Summary by Auditor",
        "",
        "| Auditor | Status | PASS | WARN | FAIL | SKIP |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for res in report["auditors"]:
        s = res["summary"]
        lines.append(
            f"| `{res['auditor']}` | **{res['overall_status']}** | {s['PASS']} | {s['WARN']} | {s['FAIL']} | {s['SKIP']} |"
        )

    gt = report["auditors"][0].get("ground_truth") or {}
    if gt:
        lines.extend(
            [
                "",
                "## Python Ground-Truth KPIs",
                "",
                "| Metric | Value |",
                "| :--- | ---: |",
                f"| Total Transactions | `{gt['total_transactions']:,}` |",
                f"| Gross Revenue | `{gt['gross_revenue']:,.2f}` |",
                f"| Net Revenue | `{gt['net_revenue']:,.2f}` |",
                f"| Total Profit | `{gt['total_profit']:,.2f}` |",
                f"| Profit Margin % (Weighted) | `{gt['profit_margin_pct']:.2f}%` |",
                f"| Avg Order Value (AOV) | `{gt['aov']:,.2f}` |",
                f"| YoY Comparable % (Oct–Aug) | `{gt['yoy_comparable_pct']:+.2f}%` |",
                f"| MoM Comparable % (Aug vs Jul) | `{gt['mom_comparable_pct']:+.2f}%` |",
                f"| Active Customers | `{gt['active_customers']:,}` |",
                f"| Repeat Customer Rate | `{gt['repeat_customer_rate_pct']:.1f}%` |",
                f"| Pre-Join Anomaly Count | `{gt['pre_join_anomaly_count']:,}` |",
                f"| Negative Profit Count | `{gt['negative_profit_count']:,}` |",
            ]
        )

    for res in report["auditors"]:
        lines.extend(["", f"## {res['auditor']} (`{res['overall_status']}`)", ""])
        lines.append("| Status | Check | Details |")
        lines.append("| :--- | :--- | :--- |")
        for c in res["checks"]:
            detail = c["detail"].replace("|", "\\|")
            lines.append(f"| **{c['status']}** | `{c['name']}` | {detail} |")

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all 3 independent BI auditors.")
    parser.add_argument("--require-raw", action="store_true", help="Fail if data/raw CSVs are missing.")
    parser.add_argument("--no-write", action="store_true", help="Only print summary; do not write reports/audit/.")
    args = parser.parse_args()

    etl_res = audit_etl_data.run_audit(require_raw=args.require_raw)
    design_res = audit_bi_design.run_audit()
    recon_res = audit_reconciliation.run_audit(ground_truth=etl_res.get("ground_truth") or None)

    auditors = [etl_res, design_res, recon_res]
    if any(a["overall_status"] == "FAIL" for a in auditors):
        overall = "FAIL"
    elif any(a["overall_status"] == "WARN" for a in auditors):
        overall = "WARN"
    else:
        overall = "PASS"

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "overall_status": overall,
        "auditors": auditors,
    }

    if not args.no_write:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        (OUT_DIR / "latest_audit_report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (OUT_DIR / "latest_audit_report.md").write_text(_render_markdown(report), encoding="utf-8")

    print(f"=== BI AUDIT HARNESS OVERALL: {overall} ===")
    for a in auditors:
        s = a["summary"]
        print(f"  [{a['overall_status']}] {a['auditor']}: PASS={s['PASS']} WARN={s['WARN']} FAIL={s['FAIL']} SKIP={s['SKIP']}")
    if not args.no_write:
        print(f"Reports written to: {OUT_DIR.relative_to(REPO_ROOT)}")
    return 1 if overall == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
