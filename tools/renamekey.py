#!/usr/bin/python3
# Voorbeeld: PKCS_MODULE=/usr/lib64/pkcs11/libsofthsm2.so \\
# HSM_SLOT_LABEL='Label' USERPIN=1234 python3 hsm.py  ~/voor_mendel.txt
import os
import sys
import pkcs11

lib = pkcs11.lib(os.environ['PKCS_MODULE'])
token = lib.get_token(token_label=os.getenv('HSM_SLOT_LABEL'))
session = token.open(user_pin=os.getenv('USERPIN'), rw=True)
os.unsetenv('USERPIN')

nameattr = pkcs11.Attribute.LABEL
classattr = pkcs11.Attribute.CLASS
cls_privkey = pkcs11.ObjectClass.PRIVATE_KEY
cls_pubkey = pkcs11.ObjectClass.PUBLIC_KEY


def getkey(mycls, name):
    attrs = {nameattr: name, classattr: mycls}
    return next(session.get_objects(attrs=attrs))


def copykey(key, name):
    key.copy({nameattr: name})


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('{} needs two args, oldkey and newkey'.format(sys.argv[0]),
              file=sys.stderr)
        sys.exit(1)
    # als het hierop faalt dan heb je het niet goed gestart.
    old, new = sys.argv[1:]  # pylint: disable=unbalanced-tuple-unpacking
    for cls in cls_privkey, cls_pubkey:
        oldkey = None  # pylint: disable=invalid-name
        newkey = None  # pylint: disable=invalid-name
        try:
            newkey = getkey(cls, new)
            print('Found (new) key {}'.format(new))
        except StopIteration:
            # newkey does not exist yet
            pass
        try:
            oldkey = getkey(cls, old)
            print('Found (old) key {}'.format(old))
            if not newkey:
                print('Copying old to {}'.format(new))
                copykey(oldkey, new)
        except StopIteration:
            print('Old key "{}" not found'.format(old))
        try:
            if not newkey:
                newkey = getkey(cls, new)
                print('Found (new) key {}'.format(new))
            if oldkey:
                print('Destroying (old) key {}'.format(old))
                oldkey.destroy()
        except Exception:  # pylint: disable=broad-except
            print('New key "{}" not found'.format(new))
