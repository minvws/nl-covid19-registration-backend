#!/usr/bin/env python3
import sys
import json
import codecs
from codecs import encode

from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey
import pkcs11

from app.harrie5.config import config
from app.harrie5.services.hsm.retrievehsmkey import get_key_id_from_public_key


def create_hsm_dbkey(dbkey, debug=True):  # pylint: disable=too-many-locals
    if debug:
        print("Starting the creation of token for provided dbkey")

    hsm_slot_label = config['DEFAULT']['hsm_slot_label']
    pin_file = config['DEFAULT']['hsm_pin_file']

    with open(pin_file, 'r') as pfile:
        pin = pfile.read().strip()

    lib = pkcs11.lib(config['DEFAULT']['hsm_pkcs_module'])
    token = lib.get_token(token_label=hsm_slot_label)
    session = token.open(rw=True, user_pin=pin)

    naclkey = PrivateKey(dbkey, encoder=Base64Encoder)
    pubkey = encode(naclkey.public_key._public_key, 'hex').decode('ASCII')  # pylint: disable=protected-access
    data_label = get_key_id_from_public_key(pubkey)
    key = session.generate_key(pkcs11.KeyType.AES, 256, label=data_label, store=True)
    initialization_vector = session.generate_random(128)

    if debug:
        print("New HSM AES key is generated and saved under label: {}".format(data_label))
        print("Saving data object")

    data = {
        'encrypted_key': encode(key.encrypt(dbkey, mechanism_param=initialization_vector), 'hex').decode(),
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


def create_keypair():
    nacl_keys = PrivateKey.generate()
    public_key = codecs.encode(nacl_keys.public_key._public_key, 'base64').decode('utf-8')  # pylint: disable=protected-access
    private_key = codecs.encode(nacl_keys._private_key, 'base64').decode('utf-8')   # pylint: disable=protected-access
    return private_key, public_key


def main():
    if len(sys.argv) > 1 and (sys.argv[1] in ["-h", '--help']):
        print("Usage: %s [base64key]" % sys.argv[0])
        print("base64key is a 32 byte aes key. If not provided a new key will be created manually and printed")

    with open('harrie5.conf', 'r') as conffile:
        config.read_file(conffile)
    do_debug = True
    if sys.argv[-1] == '--quiet':
        do_debug = False
        sys.argv = sys.argv[:-1]

    if len(sys.argv) > 1:
        dbkey = sys.argv[1]
    else:
        print('no key provided, generating my own key')
        dbkey, pubkey = create_keypair()
        print('Newly created (base64) public key: %s' % pubkey)
        print("Save this key in harrie3's ec.pub file")

    create_hsm_dbkey(dbkey, debug=do_debug)


if __name__ == "__main__":
    main()
