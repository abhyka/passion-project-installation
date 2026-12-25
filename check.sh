#!/bin/bash
# Every check for this repo. You, Claude and GitHub all run this same file.
# Usage: ./check.sh [private] [python] [js]   (nothing = everything)
set -e
cd "$(dirname "$0")"

check_private() {
  # This repo is public: no photos of people and no paths from someone's computer.
  if git ls-files data | grep .; then
    echo "Files in data/ must never be in git."; exit 1
  fi
  if git grep -nE '/(Users|home)/[A-Za-z0-9]+/' -- ':!*lock*'; then
    echo "Remove these private paths."; exit 1
  fi
}

check_python() (
  cd src/python
  uv run --locked ruff check .
  uv run --locked ruff format --check .
  uv run --locked pytest -q
)

check_js() (
  cd src/js
  npm run lint
  npm test
  npm run build
)

for part in "${@:-private python js}"; do
  for name in $part; do
    echo "== $name"
    "check_$name"
  done
done
echo "All checks passed."
