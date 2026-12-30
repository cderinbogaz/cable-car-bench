#!/bin/bash
set -eu
umask 077
export FIREWORKS_TRAINING_TIER=free PYTHONPATH=cookbook
case "${1:-}" in prepare|plan|launch) ;; *) echo 'Use prepare, plan or launch' >&2; exit 2;; esac
run_id="${RUN_ID:-sf-blender-pilot3}"
if [[ "$1" = launch && -z "${RUN_ID:-}" ]]; then echo 'Choose a fresh RUN_ID before launching' >&2; exit 2; fi
unset FIREWORKS_BASE_URL
exec .venv/bin/python -u v3/train.py "$1" --model glm-5p3-flash --surface serverless --file v3/astra.jsonl --n-eval 6 --n-train 24 --batch-size 2 --epochs 1 --max-seq-len 16384 --max-eval-tokens 6144 --lora-rank 16 --learning-rate 0.000025 --run-id "$run_id" --log-path "output/$run_id"
