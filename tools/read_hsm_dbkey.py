#!/usr/bin/env python3

import pkcs11
import sys
import os
import json
import codecs

import nacl.hash
from nacl.encoding import Base64Encoder

from app.harrie5.config import config

with open('harrie5.conf', 'r') as file:
    config.read_file(file)

label = sys.argv[1]

hsm_slot_label = config['DEFAULT']['hsm_slot_label']
pin_file = config['DEFAULT']['hsm_pin_file']

with open(pin_file, 'r') as pfile:
    pin = pfile.read().strip()

lib = pkcs11.lib(config['DEFAULT']['hsm_pkcs_module'])
token = lib.get_token(token_label=hsm_slot_label)
session = token.open(user_pin=pin, rw=True)

key_attr = {
        pkcs11.Attribute.CLASS: pkcs11.ObjectClass.SECRET_KEY,
        pkcs11.Attribute.KEY_TYPE: pkcs11.KeyType.AES,
        pkcs11.Attribute.LABEL: label
}

data_attr = {
        pkcs11.Attribute.CLASS: pkcs11.ObjectClass.DATA,
        pkcs11.Attribute.LABEL: label
}

key = next(session.get_objects(key_attr))
jsondata = next(session.get_objects(data_attr))

if not key or not jsondata:
    print("Key or/and data with label: {} not found".format(label))

data = json.loads(jsondata[pkcs11.Attribute.VALUE])
iv = codecs.decode(data['iv'], 'hex')
encrypted_dbkey = codecs.decode(data['encrypted_key'], 'hex')

dbkey = key.decrypt(encrypted_dbkey, mechanism_param=iv)

print("Found database key with value: {}".format(dbkey.decode()))

session.close()
exit(0)
