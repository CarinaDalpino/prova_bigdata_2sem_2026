from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from src.io_utils import write_json_sorted


def run_dw(input_path: Path, output_path: Path) -> None:
    catalog_path = input_path.parent / "products.json"
    catalog_docs = json.loads(catalog_path.read_text(encoding="utf-8"))
    products_by_id: dict[int, dict[str, object]] = {
        int(item["product_id"]): item for item in catalog_docs
    }

    event_type_counts: dict[str, int] = defaultdict(int)
    category_metrics: dict[str, dict[str, float]] = defaultdict(
        lambda: {"views": 0.0, "add_to_cart": 0.0, "purchases": 0.0, "revenue": 0.0}
    )

    with input_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            raw = line.strip()
            if not raw:
                continue
            ev = json.loads(raw)
            etype = str(ev.get("event_type", ""))
            pid = int(ev["product_id"])
            event_type_counts[etype] += 1

            prod = products_by_id.get(pid)
            category = str(prod["category"]) if prod else "desconhecida"
            price = float(prod["price"]) if prod else 0.0

            if etype == "view":
                category_metrics[category]["views"] += 1.0
            elif etype == "add_to_cart":
                category_metrics[category]["add_to_cart"] += 1.0
            elif etype == "purchase":
                category_metrics[category]["purchases"] += 1.0
                category_metrics[category]["revenue"] += price

    dim_products = [
        {
            "product_id": pid,
            "title": str(products_by_id[pid]["title"]),
            "category": str(products_by_id[pid]["category"]),
            "brand": str(products_by_id[pid].get("brand", "")),
            "price": round(float(products_by_id[pid]["price"]), 2),
        }
        for pid in sorted(products_by_id.keys())
    ]

    dim_event_types = [
        {"event_type": etype, "total_events": int(cnt)}
        for etype, cnt in sorted(event_type_counts.items())
    ]

    fact_category_performance = [
        {
            "category": cat,
            "views": int(metrics["views"]),
            "add_to_cart": int(metrics["add_to_cart"]),
            "purchases": int(metrics["purchases"]),
            "revenue": round(float(metrics["revenue"]), 2),
        }
        for cat, metrics in sorted(
            category_metrics.items(),
            key=lambda item: (-item[1]["revenue"], item[0]),
        )
    ]

    payload = {
        "dim_products_count": len(dim_products),
        "dim_products": dim_products,
        "dim_event_types": dim_event_types,
        "fact_category_performance": fact_category_performance,
    }
    write_json_sorted(output_path, payload)
