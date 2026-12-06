from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Iterable

from src.io_utils import write_csv


def map_stage(lines: Iterable[str]) -> list[tuple[str, int]]:
    """Etapa Map: emite (token, 1) separando por espaco em branco sem alterar caixa."""
    emitted: list[tuple[str, int]] = []
    for line in lines:
        for token in line.rstrip("\r\n").split():
            emitted.append((token, 1))
    return emitted


def shuffle_sort_stage(mapped_pairs: Iterable[tuple[str, int]]) -> list[tuple[str, list[int]]]:
    """Etapa Shuffle e Sort: agrupa contagens por palavra e ordena chaves."""
    grouped: dict[str, list[int]] = defaultdict(list)
    for word, count in mapped_pairs:
        grouped[word].append(count)
    return [(word, grouped[word]) for word in sorted(grouped.keys())]


def reduce_stage(shuffled_groups: Iterable[tuple[str, list[int]]]) -> list[dict[str, int | str]]:
    """Etapa Reduce: soma ocorrencias e ordena por count decrescente, word crescente."""
    reduced = [{"word": word, "count": sum(counts)} for word, counts in shuffled_groups]
    reduced.sort(key=lambda item: (-int(item["count"]), str(item["word"])))
    return reduced


def run_wordcount(input_path: Path, output_path: Path) -> None:
    with input_path.open("r", encoding="utf-8") as fh:
        mapped = map_stage(fh)
    shuffled = shuffle_sort_stage(mapped)
    result = reduce_stage(shuffled)
    write_csv(output_path, ["word", "count"], result)
