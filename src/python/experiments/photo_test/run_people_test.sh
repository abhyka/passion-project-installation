#!/bin/bash
# Test view B with both models, in Ollama and MLX, one after the other.
# Usage, from src/python: bash experiments/photo_test/run_people_test.sh RUN_NAME
set -uo pipefail
export HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_PROGRESS_BARS=1
run="$1"

test_model() {
  echo "== $2 ($1)"
  uv run --no-sync --group compare python -W ignore \
    experiments/photo_test/describe_people.py "$1" "$2" --run "$run"
  [ "$1" = ollama ] && ollama stop "$2"
  sleep 20 # let the Mac cool down a little between models
}

ollama pull gemma4:e4b-it-q4_K_M
test_model ollama qwen3.5:9b-q4_K_M
test_model mlx mlx-community/Qwen3.5-9B-MLX-4bit
test_model ollama gemma4:e4b-it-q4_K_M
test_model mlx mlx-community/gemma-4-e4b-it-4bit
echo "Finished. Open data/$run.html to see the photos and answers."
