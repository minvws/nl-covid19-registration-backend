#!/usr/bin/env python3
import pkcs11
import sys
import json
import codecs

import nacl.hash
from nacl.encoding import HexEncoder

from app.harrie5.config import config


def create_hsm_dbkey(dbkey, debug=True):
    if debug:
        print("Starting the creation of token for provided dbkey")

    hsm_slot_label = config['DEFAULT']['hsm_slot_label']
    pin_file = config['DEFAULT']['hsm_pin_file']

    with open(pin_file, 'r') as pfile:
        pin = pfile.read().strip()

    lib = pkcs11.lib(config['DEFAULT']['hsm_pkcs_module'])
    token = lib.get_token(token_label=hsm_slot_label)
    session = token.open(rw=True, user_pin=pin)

    data_label = nacl.hash.blake2b(dbkey.encode(), encoder=HexEncoder).decode()

    key = session.generate_key(pkcs11.KeyType.AES, 256, label=data_label, store=True)
    iv = session.generate_random(128)

    if debug:
        print("New HSM AES key is generated and saved under label: {}".format(data_label))
        print("Saving data object")

    data = {
        'encrypted_key': codecs.encode(key.encrypt(dbkey, mechanism_param=iv), 'hex').decode(),
        'iv': codecs.encode(iv, 'hex').decode()
    }

    objct = {
            pkcs11.Attribute.CLASS: pkcs11.ObjectClass.DATA,
            pkcs11.Attribute.TOKEN: True,
            pkcs11.Attribute.LABEL: data_label,
            pkcs11.Attribute.VALUE: json.dumps(data).encode()
    }

    session.create_object(objct)

    session.close()


if __name__ == "__main__":

    with open('harrie5.conf', 'r') as file:
        config.read_file(file)

    dbkey = sys.argv[1]

    create_hsm_dbkey(dbkey)

    sys.exit(0)
