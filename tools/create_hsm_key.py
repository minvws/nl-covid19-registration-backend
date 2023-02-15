#!/usr/bin/env python3
import sys
import json
import codecs
from codecs import encode
import argparse

from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey
import pkcs11

from app.harrie5.config import config
from app.harrie5.services.hsm.retrievehsmkey import get_key_id_from_public_key


def create_hsm_dbkey(dbkey, label=None, debug=False):  # pylint: disable=too-many-locals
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

    if label:
        data_label = label
    else:
        data_label = get_key_id_from_public_key(pubkey)

    key = session.generate_key(pkcs11.KeyType.AES, 256, label=data_label, store=True)
    initialization_vector = session.generate_random(128)

    if debug:
        print("New HSM AES key is generated and saved under label: {}".format(data_label))
        print("Saving data object")

    data = {
        'encrypted_key': encode(key.encrypt(dbkey, mechanism_param=initialization_vector), 'hex').decode(),
        'iv': codecs.encode(initialization_vector, 'hex').decode(),
    }

    objct = {
        pkcs11.Attribute.CLASS: pkcs11.ObjectClass.DATA,
        pkcs11.Attribute.LABEL: data_label,
    }
    objects = session.get_objects(objct)
    # Since objects is a SearchIter, you cannot determine if it has contents
    # unless you go through it.
    key_exists = False
    for key in objects:
        key_exists = True
        break
    if key_exists:
        print("Key already exists in the HSM. Creation of said key in HSM cancelled.")
        sys.exit(1)
    else:
        objct[pkcs11.Attribute.TOKEN] = True
        objct[pkcs11.Attribute.VALUE] = json.dumps(data).encode()
        objct[pkcs11.Attribute.APPLICATION] = 'harrie5'

    session.create_object(objct)
    if debug:
        print("saving key successful")
    session.close()


def create_keypair():
    nacl_keys = PrivateKey.generate()
    # pylint: disable=protected-access
    public_key = codecs.encode(nacl_keys.public_key._public_key, 'base64').decode(
        'utf-8'
    )
    private_key = codecs.encode(nacl_keys._private_key, 'base64').decode('utf-8')  # pylint: disable=protected-access
    return private_key, public_key


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog=f'{sys.argv[0]}')
    parser.add_argument(
        'base64key',
        help='base64key is a 32 byte ec key. If not provided a new key will be created automatically and printed',
        nargs='?'
    )
    parser.add_argument('-l', '--label', help='Sets the label for the created key')
    parser.add_argument('-v', '--verbose', action='store_true', help='Makes the output more verbose')

    args = parser.parse_args()

    with open('harrie5.conf', 'r') as conffile:
        config.read_file(conffile)

    if args.base64key:
        cli_dbkey = args.base64key
    else:
        print('no key provided, generating my own key')
        cli_dbkey, cli_pubkey = create_keypair()
        print('Newly created (base64) public key: %s' % cli_pubkey)
        print("Save this key in harrie3's ec.pub file")

    create_hsm_dbkey(dbkey=cli_dbkey, label=args.label, debug=args.verbose)
