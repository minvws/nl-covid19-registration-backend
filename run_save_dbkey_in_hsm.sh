#!/bin/bash
[[ -d .venv ]] && source .venv/bin/activate
[[ -f .env ]] && source .env

# echo "Creating HSM tokens to encrypt and store $1"
# VALUE_FILE=$(mktemp -u /tmp/test.XXXXXXXXXX)
# echo "Storing value in: $VALUE_FILE"
# python -m tools.create_hsm_key $1 > $VALUE_FILE
# LABEL=$(python -m tools.get_hsm_key_label $1 || exit 1)
# echo "Label created: $LABEL"
# pkcs11-tool --module /usr/lib/softhsm/libsofthsm2.so -w $VALUE_FILE --label $LABEL --token-label token --type data

# VALUE=$(python -m tools.create_hsm_key $1 || exit 1)

# echo $LABEL
# echo $VALUE

echo "Creating HSM tokens to encrypt and store $1"
python -m tools.create_hsm_key $1
