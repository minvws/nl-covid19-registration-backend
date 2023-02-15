#!/usr/bin/env python3
import sys
import pkcs11

from app.harrie5.services.hsm.retrievehsmkey import get_key_id_from_private_key
from app.harrie5.config import config


def delete_hsm_dbkey(dbkey, debug=False):
    if debug:
        print("Deleting object and keys for the provided dbkey")

    hsm_slot_label = config['DEFAULT']['hsm_slot_label']
    pin_file = config['DEFAULT']['hsm_pin_file']

    with open(pin_file, 'r') as pfile:
        pin = pfile.read().strip()

    lib = pkcs11.lib(config['DEFAULT']['hsm_pkcs_module'])
    token = lib.get_token(token_label=hsm_slot_label)
    session = token.open(rw=True, user_pin=pin)

    data_label = get_key_id_from_private_key(dbkey)

    key_attr = {
        pkcs11.Attribute.CLASS: pkcs11.ObjectClass.SECRET_KEY,
        pkcs11.Attribute.KEY_TYPE: pkcs11.KeyType.AES,
        pkcs11.Attribute.LABEL: data_label,
    }

    data_attr = {pkcs11.Attribute.CLASS: pkcs11.ObjectClass.DATA, pkcs11.Attribute.LABEL: data_label}

    try:
        next(session.get_objects(key_attr))
        next(session.get_objects(data_attr))
    except StopIteration:
        if debug:
            print(
                "Trying to delete non-existing dbkey objects for %s. "
                "Either key or data object does not exist. Quitting." % data_label
            )
        return

    # Remove keys
    for key_object in session.get_objects(key_attr):
        key_object.destroy()

    # Remove data objects
    for data_object in session.get_objects(data_attr):
        data_object.destroy()

    session.close()
    if debug:
        print("Done.")


def main():
    do_debug = False

    with open('harrie5.conf', 'r') as file:
        config.read_file(file)

    if sys.argv[-1] == '--verbose':
        do_debug = True
        sys.argv = sys.argv[:-1]
    if len(sys.argv) == 1:
        print('need at least one argument dbkey (next to optional argument --quiet)')
        sys.exit(1)
    dbkey = sys.argv[1]

    delete_hsm_dbkey(dbkey, do_debug)


if __name__ == "__main__":
    main()
