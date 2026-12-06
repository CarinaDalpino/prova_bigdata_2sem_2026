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

if [ "$STAGE" != "api" ]; then
mkdir -p "$(dirname "$OUTPUT_PATH")"
fi

if python3 -c "import pyspark" >/dev/null 2>&1; then
if [ "$STAGE" = "api" ]; then
exec python3 -m src.cli --stage "$STAGE" --input "$INPUT_PATH" --port "$PORT"
else
exec python3 -m src.cli --stage "$STAGE" --input "$INPUT_PATH" --output "$OUTPUT_PATH"
fi
fi

if [ -f /.dockerenv ]; then
echo "Ambiente sem pyspark dentro do container." >&2
exit 1
fi

to_repo_rel() {
local target="$1"
local abs_target
abs_target="$(cd "$(dirname "$target")" && pwd)/$(basename "$target")"
case "$abs_target" in
"$SCRIPT_DIR"/*)
  printf '%s\n' "${abs_target#"$SCRIPT_DIR"/}"
  return 0
  ;;
*)
  return 1
  ;;
esac
}

REL_INPUT="$(to_repo_rel "$INPUT_PATH")" || {
echo "Entrada fora do diretorio do repositorio requer pyspark no host ou caminho dentro do repo: $INPUT_PATH" >&2
exit 1
}

if [ "$STAGE" = "api" ]; then
exec docker run --rm \
-p "${PORT}:${PORT}" \
-v "$SCRIPT_DIR:/app" \
-w /app \
prova-bd:latest \
"$STAGE" --input "/app/$REL_INPUT" --port "$PORT"
else
REL_OUTPUT="$(to_repo_rel "$OUTPUT_PATH")" || {
echo "Saida fora do diretorio do repositorio requer pyspark no host ou caminho dentro do repo: $OUTPUT_PATH" >&2
exit 1
}
exec docker run --rm \
-v "$SCRIPT_DIR:/app" \
-w /app \
prova-bd:latest \
"$STAGE" --input "/app/$REL_INPUT" --output "/app/$REL_OUTPUT"
fi
