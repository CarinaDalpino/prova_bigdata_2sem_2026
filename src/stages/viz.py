from __future__ import annotations

import csv
from pathlib import Path

from src.io_utils import fmt_two_decimals, write_csv


def run_viz(input_path: Path, output_path: Path) -> None:
    records: list[tuple[str, float, int]] = []
    with input_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for idx, row in enumerate(reader, start=1):
            category = str(row.get("category", "")).strip()
            raw_revenue = row.get("revenue")
            if not category or raw_revenue is None or str(raw_revenue).strip() == "":
                continue
            revenue = float(raw_revenue)
            raw_rank = row.get("rank")
            rank = int(raw_rank) if raw_rank is not None and str(raw_rank).strip() != "" else idx
            records.append((category, revenue, rank))

    records.sort(key=lambda item: (item[2], item[0]))
    total_revenue = sum(item[1] for item in records)

    rows = [
        {
            "category": category,
            "revenue": fmt_two_decimals(revenue),
            "rank": rank,
            "pct_share": fmt_two_decimals((revenue / total_revenue) * 100.0) if total_revenue > 0 else fmt_two_decimals(0.0),
        }
        for category, revenue, rank in records
    ]
    write_csv(output_path, ["category", "revenue", "rank", "pct_share"], rows)
