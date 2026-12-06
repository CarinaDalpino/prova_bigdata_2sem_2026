#!/usr/bin/env bash
set -euo pipefail

INPUT_DIR="${1:-data/amostra}"
OUTPUT_DIR="${2:-/tmp/aws_lab_local_out}"

python3 aws-lab/job/etl_job.py --local-input "$INPUT_DIR" --local-output "$OUTPUT_DIR"
echo "Saidas geradas em: $OUTPUT_DIR"
find "$OUTPUT_DIR" -maxdepth 3 -type f
