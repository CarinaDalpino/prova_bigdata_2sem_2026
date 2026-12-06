from __future__ import annotations

import json
import string
from pathlib import Path

from src.io_utils import write_csv

POSITIVE_WORDS = {
    "excelente",
    "adorei",
    "recomendo",
    "otima",
    "rapida",
    "satisfeito",
    "perfeito",
    "funcionou",
    "bem",
    "gostei",
    "muito",
    "bastante",
    "super",
    "qualidade",
}

NEGATIVE_WORDS = {
    "pessimo",
    "quebrou",
    "nao",
    "ruim",
    "defeito",
    "horrivel",
    "decepcionado",
    "fraco",
    "perda",
}


def _classify_text(text: str) -> tuple[int, str]:
    raw_tokens = text.split()
    token_count = len(raw_tokens)
    pos_hits = 0
    neg_hits = 0
    for tok in raw_tokens:
        norm = tok.lower().strip(string.punctuation)
        if norm in POSITIVE_WORDS:
            pos_hits += 1
        elif norm in NEGATIVE_WORDS:
            neg_hits += 1
    if pos_hits > neg_hits:
        sentiment = "pos"
    elif neg_hits > pos_hits:
        sentiment = "neg"
    else:
        sentiment = "neu"
    return token_count, sentiment


def run_nlp(input_path: Path, output_path: Path) -> None:
    rows: list[dict[str, object]] = []
    raw_text = input_path.read_text(encoding="utf-8")
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        record = json.loads(stripped)
        review_id = str(record["review_id"])
        text = str(record.get("text", ""))
        tokens, sentiment = _classify_text(text)
        rows.append(
            {
                "review_id": review_id,
                "tokens": tokens,
                "sentiment": sentiment,
            }
        )
    rows.sort(key=lambda r: str(r["review_id"]))
    write_csv(output_path, ["review_id", "tokens", "sentiment"], rows)
