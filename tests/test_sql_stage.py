import csv
import json
import subprocess
from collections import defaultdict
from pathlib import Path

def test_sql_revenue_matches_manual_purchase_sum():
    repo_root = Path(__file__).resolve().parent.parent
    rel_out = ".tmp_test_sql/revenue_by_category.csv"
    out_csv = repo_root / rel_out
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    if out_csv.exists():
        out_csv.unlink()
    subprocess.run(["./run.sh", "sql", "--input", "data/amostra", "--output", rel_out], cwd=repo_root, check=True)
    products = {int(p["product_id"]): p for p in json.loads((repo_root / "data/amostra/products.json").read_text(encoding="utf-8"))}
    totals = defaultdict(float)
    for line in (repo_root / "data/amostra/events.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            ev = json.loads(line)
            if ev.get("event_type") == "purchase":
                totals[products[int(ev["product_id"])]["category"]] += float(ev["price"])
    expected_order = sorted(totals.keys(), key=lambda c: (-round(totals[c], 2), c))
    with out_csv.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["category", "revenue"]
    assert [r[0] for r in rows[1:]] == expected_order
    assert {r[0]: r[1] for r in rows[1:]} == {c: f"{totals[c]:.2f}" for c in expected_order}
