#!/bin/bash
[[ -d .venv ]] && source .venv/bin/activate
[[ -f .env ]] && source .env

echo "Creating HSM tokens to encrypt and store $1"
python -m tools.create_hsm_key $1