from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from src.io_utils import write_json_sorted


def run_viz(input_path: Path, output_path: Path) -> None:
    catalog_path = input_path.parent / "products.json"
    catalog_docs = json.loads(catalog_path.read_text(encoding="utf-8"))
    products_by_id: dict[int, dict[str, object]] = {
        int(item["product_id"]): item for item in catalog_docs
    }

    event_totals: dict[str, int] = defaultdict(int)
    category_revenue: dict[str, float] = defaultdict(float)

    with input_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            raw = line.strip()
            if not raw:
                continue
            ev = json.loads(raw)
            etype = str(ev.get("event_type", ""))
            pid = int(ev["product_id"])
            event_totals[etype] += 1

            if etype == "purchase" and pid in products_by_id:
                cat = str(products_by_id[pid]["category"])
                category_revenue[cat] += float(products_by_id[pid]["price"])

    total_rev = sum(category_revenue.values())
    revenue_share_chart = [
        {
            "category": cat,
            "revenue": round(rev, 2),
            "share_pct": round((rev / total_rev) * 100.0, 2) if total_rev > 0 else 0.0,
        }
        for cat, rev in sorted(
            category_revenue.items(), key=lambda pair: (-pair[1], pair[0])
        )
    ]

    funnel_chart = [
        {"stage": "view", "count": int(event_totals["view"])},
        {"stage": "add_to_cart", "count": int(event_totals["add_to_cart"])},
        {"stage": "purchase", "count": int(event_totals["purchase"])},
    ]

    payload = {
        "total_revenue": round(total_rev, 2),
        "funnel_chart": funnel_chart,
        "revenue_share_chart": revenue_share_chart,
    }
    write_json_sorted(output_path, payload)
