#!/bin/bash
[[ -d .venv ]] && source .venv/bin/activate
[[ -f .env ]] && source .env

echo "Reading data object with label: $1"
python -m tools.read_hsm_dbkey $1 || exit 1
