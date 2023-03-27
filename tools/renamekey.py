#!/usr/bin/python3
import sys
import argparse
import pkcs11

from app.harrie5.config import config


NAME_ATTR = pkcs11.Attribute.LABEL
CLASS_ATTR = pkcs11.Attribute.CLASS


def getkey(mycls, name, session):
    attrs = {NAME_ATTR: name, CLASS_ATTR: mycls}
    return next(session.get_objects(attrs=attrs))


def copykey(key, name):
    key.copy({NAME_ATTR: name})


def main():  # pylint: disable=too-many-locals
    parser = argparse.ArgumentParser(prog=f'{sys.argv[0]}')
    parser.add_argument('oldkey', help='Name of the old key (newkey will be renamed to this)')
    parser.add_argument('newkey', help='Key to be renamed')
    parser.add_argument(
        '-x', '--x25519', action='store_true', help='Look for keys that use x25519 encryption'
    )

    args = parser.parse_args()

    with open('harrie5.conf', 'r') as conf_file:
        config.read_file(conf_file)

    hsm_slot_label = config['DEFAULT']['hsm_slot_label']
    pin_file = config['DEFAULT']['hsm_pin_file']
    with open(pin_file, 'r') as p_file:
        pin = p_file.read().strip()

    lib = pkcs11.lib(config['DEFAULT']['hsm_pkcs_module'])
    token = lib.get_token(token_label=hsm_slot_label)
    with token.open(rw=True, user_pin=pin) as session:
        if args.x25519:
            cls_privkey = pkcs11.ObjectClass.SECRET_KEY
            cls_pubkey = pkcs11.ObjectClass.DATA
        else:
            cls_privkey = pkcs11.ObjectClass.PRIVATE_KEY
            cls_pubkey = pkcs11.ObjectClass.PUBLIC_KEY

        # als het hierop faalt dan heb je het niet goed gestart.
        old, new = args.oldkey, args.newkey
        for cls in cls_privkey, cls_pubkey:
            old_key = None
            new_key = None
            try:
                new_key = getkey(cls, new, session)
                print('Found (new) key {}'.format(new))
            except StopIteration:
                # new_key does not exist yet
                pass
            try:
                old_key = getkey(cls, old, session)
                print('Found (old) key {}'.format(old))
                if not new_key:
                    print('Copying old to {}'.format(new))
                    copykey(old_key, new)
            except StopIteration:
                print('Old key "{}" not found'.format(old))
            try:
                if not new_key:
                    new_key = getkey(cls, new, session)
                    print('Found (new) key {}'.format(new))
                if old_key:
                    print('Destroying (old) key {}'.format(old))
                    old_key.destroy()
            except Exception:  # pylint: disable=broad-except
                print('New key "{}" not found'.format(new))


if __name__ == '__main__':
    main()
