from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.io_utils import write_json_sorted

FIELD_ORDER = ("product_id", "category", "brand", "price", "title")


def _normalize_doc(item: dict[str, Any]) -> dict[str, Any]:
    """Normaliza tipos e preserva exatamente a ordem de campos exigida."""
    return {
        "product_id": int(item["product_id"]),
        "category": str(item["category"]),
        "brand": str(item["brand"]),
        "price": float(item["price"]),
        "title": str(item["title"]),
    }


def parse_catalog(raw_text: str) -> list[dict[str, Any]]:
    """Parser do catalogo: le JSON e normaliza cada documento."""
    parsed = json.loads(raw_text)
    if not isinstance(parsed, list):
        raise ValueError("Catalogo esperado como lista JSON de produtos.")
    return [_normalize_doc(entry) for entry in parsed]


def print_catalog(docs: list[dict[str, Any]]) -> str:
    """Printer do catalogo: serializa documentos mantendo a ordem de campos."""
    normalized_docs = [_normalize_doc(entry) for entry in docs]
    return json.dumps(normalized_docs, ensure_ascii=False, indent=2, sort_keys=False)


def query_count_by_category(docs: list[dict[str, Any]]) -> dict[str, int]:
    """Agregacao documental: conta produtos por categoria com chaves ordenadas."""
    counts: dict[str, int] = defaultdict(int)
    for doc in docs:
        counts[str(doc["category"])] += 1
    return {category: counts[category] for category in sorted(counts.keys())}


def run_nosql(input_path: Path, output_path: Path) -> None:
    raw_text = input_path.read_text(encoding="utf-8")
    docs = parse_catalog(raw_text)
    summary = query_count_by_category(docs)
    write_json_sorted(output_path, summary)
