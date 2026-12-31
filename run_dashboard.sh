#!/usr/bin/env bash

set -e

cd "$(dirname "$0")"

source .venv/bin/activate

python -m streamlit run dashboard/app.py \
    --server.address 127.0.0.1 \
    --server.port 8501
