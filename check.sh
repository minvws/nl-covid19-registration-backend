#!/bin/bash
[[ -d .venv ]] && source .venv/bin/activate
[[ -f .env ]] && source .env

python -m tools.check "$@"
