#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="${SCRIPT_DIR}:${PYTHONPATH:-}"

STAGE="${1:-}"
if [ -z "$STAGE" ]; then
  echo "Uso: ./run.sh <estagio> --input <caminho_entrada> [--output <caminho_saida>] [--port <porta>]" >&2
  exit 1
fi

case "$STAGE" in
  wordcount|stream|nosql|rdd|sql|ml|nlp|dw|viz|pipeline|api)
    ;;
  *)
    echo "Estagio desconhecido: $STAGE" >&2
    exit 1
    ;;
esac

shift

INPUT_PATH=""
OUTPUT_PATH=""
PORT="8000"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --input)
      INPUT_PATH="${2:-}"
      shift 2
      ;;
    --output)
      OUTPUT_PATH="${2:-}"
      shift 2
      ;;
    --port)
      PORT="${2:-}"
      shift 2
      ;;
    *)
      echo "Parametro desconhecido: $1" >&2
      exit 1
      ;;
  esac
done

if [ -z "$INPUT_PATH" ] || [ ! -e "$INPUT_PATH" ]; then
  echo "Caminho de entrada inexistente ou nao informado: $INPUT_PATH" >&2
  exit 1
fi

if [ "$STAGE" != "api" ] && [ -z "$OUTPUT_PATH" ]; then
  echo "Parametro --output obrigatorio para o estagio: $STAGE" >&2
  exit 1
fi

if [ "$STAGE" = "api" ]; then
  exec python3 -m src.cli --stage "$STAGE" --input "$INPUT_PATH" --port "$PORT"
else
  mkdir -p "$(dirname "$OUTPUT_PATH")"
  exec python3 -m src.cli --stage "$STAGE" --input "$INPUT_PATH" --output "$OUTPUT_PATH"
fi
