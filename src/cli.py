from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.stages.api import run_api
from src.stages.dw import run_dw
from src.stages.ml import run_ml
from src.stages.nlp import run_nlp
from src.stages.nosql import run_nosql
from src.stages.pipeline import run_pipeline
from src.stages.rdd import run_rdd
from src.stages.sql import run_sql
from src.stages.stream import run_stream
from src.stages.viz import run_viz
from src.stages.wordcount import run_wordcount


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="src.cli")
    parser.add_argument("--stage", required=True)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=False, type=Path)
    parser.add_argument("--port", required=False, type=int, default=8000)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    stage = args.stage

    if not args.input.exists():
        print(f"Entrada inexistente: {args.input}", file=sys.stderr)
        return 1

    if stage == "wordcount":
        run_wordcount(args.input, args.output)
    elif stage == "stream":
        run_stream(args.input, args.output)
    elif stage == "nosql":
        run_nosql(args.input, args.output)
    elif stage == "rdd":
        run_rdd(args.input, args.output)
    elif stage == "sql":
        run_sql(args.input, args.output)
    elif stage == "ml":
        run_ml(args.input, args.output)
    elif stage == "nlp":
        run_nlp(args.input, args.output)
    elif stage == "dw":
        run_dw(args.input, args.output)
    elif stage == "viz":
        run_viz(args.input, args.output)
    elif stage == "pipeline":
        run_pipeline(args.input, args.output)
    elif stage == "api":
        run_api(args.input, args.output, port=args.port)
    else:
        print(f"Estagio ainda nao implementado: {stage}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
