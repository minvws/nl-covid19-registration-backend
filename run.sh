#!/bin/bash
[[ -d .venv ]] && source .venv/bin/activate
source .env
python -m app.harrie5
