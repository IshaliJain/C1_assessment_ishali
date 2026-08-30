#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

# Generate sample CSVs when the generator exists (idempotent — same seed reproduces files)
if [[ -f src/data_generation/generate_sample_data.py ]]; then
  python3 src/data_generation/generate_sample_data.py
fi
