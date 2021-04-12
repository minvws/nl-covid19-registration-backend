#!/usr/bin/env python3
import sys
import json
import codecs
from os import urandom
from base64 import b64encode

import nacl.hash
from nacl.encoding import HexEncoder

import pkcs11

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
    initialization_vector = session.generate_random(128)

    if debug:
        print("New HSM AES key is generated and saved under label: {}".format(data_label))
        print("Saving data object")

    data = {
        'encrypted_key': codecs.encode(key.encrypt(dbkey, mechanism_param=initialization_vector), 'hex').decode(),
        'iv': codecs.encode(initialization_vector, 'hex').decode()
    }

    objct = {
        pkcs11.Attribute.CLASS: pkcs11.ObjectClass.DATA,
        pkcs11.Attribute.TOKEN: True,
        pkcs11.Attribute.LABEL: data_label,
        pkcs11.Attribute.VALUE: json.dumps(data).encode()
    }

    session.create_object(objct)

    session.close()


def main():
    with open('harrie5.conf', 'r') as file:
        config.read_file(file)
    try:
        dbkey = sys.argv[1]
    except IndexError:
        print('no key provided, generating my own key')
        dbkey = b64encode(urandom(32)).decode('utf-8')

    create_hsm_dbkey(dbkey)


if __name__ == "__main__":
    main()
