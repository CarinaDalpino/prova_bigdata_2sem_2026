from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path
from typing import Any, Iterable, Sequence


def fmt_two_decimals(value: float | int) -> str:
    """Formata valores monetarios e percentuais com exatamente 2 casas decimais."""
    return f"{float(value):.2f}"


def write_csv(output_path: Path, fieldnames: Sequence[str], rows: Iterable[dict[str, Any]]) -> None:
    """Grava CSV em UTF-8, separador ',', com cabecalho, '\\n' e sem indice."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=list(fieldnames),
            delimiter=",",
            lineterminator="\n",
            extrasaction="ignore",
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_json_sorted(output_path: Path, payload: Any) -> None:
    """Grava JSON em UTF-8 com chaves ordenadas."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")


def consolidate_spark_part_file(spark_out_dir: Path, final_output_path: Path) -> None:
    """Move o unico arquivo part-* gerado pelo Spark para o caminho final desejado."""
    part_files = sorted(spark_out_dir.glob("part-*"))
    if not part_files:
        raise FileNotFoundError(f"Nenhum arquivo part-* encontrado em {spark_out_dir}")
    final_output_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(part_files[0], final_output_path)
