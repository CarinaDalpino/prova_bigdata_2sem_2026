from __future__ import annotations

import csv
from pathlib import Path

from src.io_utils import fmt_two_decimals, write_csv


def run_dw(input_path: Path, output_path: Path) -> None:
    records: list[tuple[str, float]] = []
    with input_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            category = str(row.get("category", "")).strip()
            raw_revenue = row.get("revenue")
            if not category or raw_revenue is None or str(raw_revenue).strip() == "":
                continue
            records.append((category, float(raw_revenue)))

    ranked = sorted(records, key=lambda item: (-item[1], item[0]))[:5]
    rows = [
        {
            "category": category,
            "revenue": fmt_two_decimals(revenue),
            "rank": idx,
        }
        for idx, (category, revenue) in enumerate(ranked, start=1)
    ]
    write_csv(output_path, ["category", "revenue", "rank"], rows)
