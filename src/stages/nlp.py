from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from src.io_utils import write_json_sorted

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def run_nlp(input_path: Path, output_path: Path) -> None:
    catalog_path = input_path.parent / "products.json"
    texts: list[str] = []

    if catalog_path.exists():
        catalog_docs = json.loads(catalog_path.read_text(encoding="utf-8"))
        for item in catalog_docs:
            if "title" in item and item["title"]:
                texts.append(str(item["title"]))

    if not texts:
        raw_text = input_path.read_text(encoding="utf-8")
        for line in raw_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("{"):
                ev = json.loads(stripped)
                if "title" in ev and ev["title"]:
                    texts.append(str(ev["title"]))
            else:
                texts.append(stripped)

    token_counts: Counter[str] = Counter()
    for doc in texts:
        tokens = _TOKEN_RE.findall(doc.lower())
        token_counts.update(tokens)

    ranked_terms = [
        {"term": term, "count": int(cnt)}
        for term, cnt in sorted(
            token_counts.items(), key=lambda pair: (-pair[1], pair[0])
        )
    ]

    payload = {
        "documents_analyzed": len(texts),
        "total_tokens": int(sum(token_counts.values())),
        "unique_terms": len(token_counts),
        "top_terms": ranked_terms,
    }
    write_json_sorted(output_path, payload)
