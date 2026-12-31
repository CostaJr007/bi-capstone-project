#!/usr/bin/env python3
"""Auditor 2: BI Design, Clean Presentation & Best Practices Auditor.

Inspects dashboards/accenture_theme.json and PBIR page/visual JSON files under
dashboards/powerbi/RetailBI.Report to detect:
  - Canvas boundary violations
  - Visual overlaps / layout collisions
  - Missing titles or redundant subtitles
  - Theme consistency and palette hygiene
  - Donut chart truncation / legend clutter risks
  - KPI card display unit & font truncation risks
  - Empty visual query projections or missing headers/takeaways

Usage:
    python scripts/audit_bi_design.py
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
THEME_PATH = REPO_ROOT / "dashboards" / "accenture_theme.json"
REPORT_PAGES_DIR = REPO_ROOT / "dashboards" / "powerbi" / "RetailBI.Report" / "definition" / "pages"


def _check(name: str, status: str, detail: str, metric: Any = None) -> dict[str, Any]:
    entry: dict[str, Any] = {"name": name, "status": status, "detail": detail}
    if metric is not None:
        entry["metric"] = metric
    return entry


def _get_literal(obj: Any, path: list[str]) -> Any:
    cur = obj
    for key in path:
        if isinstance(cur, dict) and key in cur:
            cur = cur[key]
        else:
            return None
    if isinstance(cur, list) and cur:
        cur = cur[0]
    if isinstance(cur, dict):
        props = cur.get("properties", {})
        return props
    return None


def _lit_val(props: dict[str, Any] | None, key: str) -> str | None:
    if not isinstance(props, dict) or key not in props:
        return None
    node = props[key]
    try:
        return str(node["expr"]["Literal"]["Value"])
    except (KeyError, TypeError):
        return None


def _overlap_area(a: dict[str, float], b: dict[str, float]) -> float:
    ax1, ay1 = a["x"], a["y"]
    ax2, ay2 = ax1 + a["width"], ay1 + a["height"]
    bx1, by1 = b["x"], b["y"]
    bx2, by2 = bx1 + b["width"], by1 + b["height"]
    ox = max(0.0, min(ax2, bx2) - max(ax1, bx1))
    oy = max(0.0, min(ay2, by2) - max(ay1, by1))
    return ox * oy


def _extract_textbox_text(visual: dict[str, Any]) -> str:
    parts: list[str] = []
    general = visual.get("objects", {}).get("general", [])
    for item in general:
        for para in item.get("properties", {}).get("paragraphs", []):
            for run in para.get("textRuns", []):
                val = run.get("value", "")
                if val:
                    parts.append(val)
    return " ".join(parts).strip()


def run_audit() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    # 1. Theme audit
    if not THEME_PATH.exists():
        checks.append(_check("theme_file_exists", "FAIL", "Missing dashboards/accenture_theme.json."))
    else:
        theme = json.loads(THEME_PATH.read_text(encoding="utf-8"))
        colors = theme.get("dataColors", [])
        subtitle_show = None
        try:
            subtitle_show = theme["visualStyles"]["*"]["*"]["subTitle"][0]["show"]
        except (KeyError, IndexError, TypeError):
            pass

        checks.append(
            _check(
                "theme_palette_hygiene",
                "PASS" if len(colors) >= 4 else "WARN",
                f"Theme '{theme.get('name', 'unnamed')}' defines {len(colors)} data colors, bg={theme.get('background')}.",
                {"data_colors": len(colors), "background": theme.get("background")},
            )
        )
        checks.append(
            _check(
                "theme_subtitles_disabled",
                "PASS" if subtitle_show is False else "WARN",
                f"Global subTitle.show = {subtitle_show} (clean presentation prefers false to avoid redundant captions).",
                subtitle_show,
            )
        )

    # 2. Pages & visuals audit
    pages_meta_path = REPORT_PAGES_DIR / "pages.json"
    if not pages_meta_path.exists():
        checks.append(_check("report_pages_exist", "FAIL", "Missing RetailBI.Report pages.json."))
        return _finalize("bi-design-auditor", checks)

    pages_meta = json.loads(pages_meta_path.read_text(encoding="utf-8"))
    page_order: list[str] = pages_meta.get("pageOrder", [])
    checks.append(
        _check(
            "report_page_count",
            "PASS" if len(page_order) == 5 else "WARN",
            f"Found {len(page_order)} report pages: {page_order}",
            len(page_order),
        )
    )

    out_of_bounds: list[str] = []
    overlaps: list[str] = []
    missing_titles: list[str] = []
    empty_visuals: list[str] = []
    donut_warnings: list[str] = []
    card_warnings: list[str] = []
    pages_missing_header: list[str] = []
    visual_count = 0

    for page_id in page_order:
        pdir = REPORT_PAGES_DIR / page_id
        pjson = json.loads((pdir / "page.json").read_text(encoding="utf-8"))
        pw = float(pjson.get("width", 1280))
        ph = float(pjson.get("height", 720))
        display_name = pjson.get("displayName", page_id)

        boxes: list[tuple[str, str, dict[str, float]]] = []
        has_header_tb = False

        for vf in sorted((pdir / "visuals").glob("*/visual.json")):
            visual_count += 1
            data = json.loads(vf.read_text(encoding="utf-8"))
            vname = vf.parent.name
            pos = data.get("position", {})
            v = data.get("visual", {})
            vtype = v.get("visualType", "unknown")

            x = float(pos.get("x", 0))
            y = float(pos.get("y", 0))
            w = float(pos.get("width", 0))
            h = float(pos.get("height", 0))
            box = {"x": x, "y": y, "width": w, "height": h}
            boxes.append((vname, vtype, box))

            # Canvas bounds check
            if x < -0.5 or y < -0.5 or (x + w) > pw + 1.0 or (y + h) > ph + 1.0:
                out_of_bounds.append(f"{display_name}/{vname}({vtype}): x={x},y={y},w={w},h={h} vs {pw}x{ph}")

            if vtype == "textbox":
                txt = _extract_textbox_text(v)
                if y <= 10 and txt:
                    has_header_tb = True
                if len(txt) > 220:
                    card_warnings.append(f"{display_name}/{vname}: textbox exceeds 220 chars ({len(txt)} chars).")
                continue

            # Data projection check
            qstate = v.get("query", {}).get("queryState", {})
            proj_count = sum(len(role.get("projections", [])) for role in qstate.values() if isinstance(role, dict))
            if proj_count == 0:
                empty_visuals.append(f"{display_name}/{vname}({vtype})")

            # Title check (clean labeling)
            tprops = _get_literal(v.get("visualContainerObjects", {}), ["title"])
            tshow = _lit_val(tprops, "show")
            ttext = _lit_val(tprops, "text")
            if vtype != "slicer" and (tshow != "true" or not ttext or ttext.strip("'") == ""):
                missing_titles.append(f"{display_name}/{vname}({vtype})")

            # Donut chart best-practice checks
            if vtype == "donutChart":
                leg_props = _get_literal(v.get("objects", {}), ["legend"])
                lbl_props = _get_literal(v.get("objects", {}), ["labels"])
                center_props = _get_literal(v.get("objects", {}), ["centerValue"]) or _get_literal(
                    v.get("objects", {}), ["total"]
                )
                if _lit_val(leg_props, "show") != "false":
                    donut_warnings.append(f"{display_name}/{vname}: donut legend is not explicitly hidden.")
                if _lit_val(lbl_props, "show") != "true":
                    donut_warnings.append(f"{display_name}/{vname}: donut detail labels are not explicitly enabled.")
                if center_props is None:
                    donut_warnings.append(
                        f"{display_name}/{vname}: donut Center value not explicitly sized/disabled (may truncate as '14.3...')."
                    )

            # KPI card truncation check (horizontal & vertical title-wrap risk)
            if vtype == "card":
                lbl_props = _get_literal(v.get("objects", {}), ["labels"])
                fs_raw = _lit_val(lbl_props, "fontSize")
                if fs_raw:
                    try:
                        fs = float(fs_raw.rstrip("Dd"))
                        if fs > 18 and w < 260:
                            card_warnings.append(
                                f"{display_name}/{vname}: card fontSize={fs} may overflow width={w}."
                            )
                    except ValueError:
                        pass
                if ttext and h <= 92:
                    clean_t = ttext.strip("'")
                    # Approximate single-line title capacity in px at ~10.5pt Semibold (chars * ~7.8 + 20px padding)
                    if len(clean_t) * 8.2 + 20 > w:
                        card_warnings.append(
                            f"{display_name}/{vname}: card title '{clean_t}' may wrap to 2 lines and clip callout value inside h={h}, w={w}."
                        )

        if not has_header_tb:
            pages_missing_header.append(display_name)

        # Pairwise overlap check (> 4 sq px tolerance)
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                n1, t1, b1 = boxes[i]
                n2, t2, b2 = boxes[j]
                area = _overlap_area(b1, b2)
                if area > 4.0:
                    overlaps.append(f"{display_name}: {n1}({t1}) overlaps {n2}({t2}) by {area:.0f}px^2")

    checks.append(
        _check(
            "canvas_bounds",
            "PASS" if not out_of_bounds else "FAIL",
            f"Checked {visual_count} visuals across {len(page_order)} pages; out_of_bounds={len(out_of_bounds)}."
            + (f" Examples: {out_of_bounds[:3]}" if out_of_bounds else ""),
            len(out_of_bounds),
        )
    )
    checks.append(
        _check(
            "visual_overlaps",
            "PASS" if not overlaps else "FAIL",
            f"{len(overlaps)} visual overlap collision(s) detected."
            + (f" Examples: {overlaps[:3]}" if overlaps else ""),
            len(overlaps),
        )
    )
    checks.append(
        _check(
            "non_empty_visuals",
            "PASS" if not empty_visuals else "FAIL",
            f"{len(empty_visuals)} data visual(s) have zero bound fields."
            + (f" {empty_visuals}" if empty_visuals else ""),
            len(empty_visuals),
        )
    )
    checks.append(
        _check(
            "visual_titles_present",
            "PASS" if not missing_titles else "WARN",
            f"{len(missing_titles)} non-slicer visual(s) missing explicit title."
            + (f" {missing_titles[:5]}" if missing_titles else ""),
            len(missing_titles),
        )
    )
    checks.append(
        _check(
            "page_headers_present",
            "PASS" if not pages_missing_header else "WARN",
            f"Pages missing top header textbox: {pages_missing_header}" if pages_missing_header else "All 5 pages have top header banners.",
            len(pages_missing_header),
        )
    )
    checks.append(
        _check(
            "donut_chart_readability",
            "PASS" if not donut_warnings else "WARN",
            f"{len(donut_warnings)} donut readability note(s)."
            + (f" {donut_warnings}" if donut_warnings else ""),
            len(donut_warnings),
        )
    )
    checks.append(
        _check(
            "card_and_text_hygiene",
            "PASS" if not card_warnings else "WARN",
            f"{len(card_warnings)} card/textbox hygiene note(s)."
            + (f" {card_warnings}" if card_warnings else ""),
            len(card_warnings),
        )
    )

    return _finalize("bi-design-auditor", checks)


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
    parser = argparse.ArgumentParser(description="BI Design & Clean Presentation Auditor")
    parser.add_argument("--json-out", type=Path, help="Optional path to write JSON report.")
    args = parser.parse_args()

    result = run_audit()
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[{result['auditor']}] OVERALL={result['overall_status']} summary={result['summary']}")
    for c in result["checks"]:
        print(f"  - [{c['status']}] {c['name']}: {c['detail']}")
    return 1 if result["overall_status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
