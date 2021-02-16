#!/bin/env python3

import os
import sys
import argparse
import nacl.public
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Generate key')
    arg_group = parser.add_mutually_exclusive_group(required=True)
    arg_group.add_argument('-p', '--pair', help='Use public/private key pair encryption', action='store_true')
    arg_group.add_argument('-s', '--symmetric', help='Use symmetric key encryption', action='store_true')
    parser.add_argument('-n', '--name', help='Keyfile name', default=None)
    parser.add_argument('-P', '--public', help='Show public key', action='store_true')

    args = parser.parse_args()

    key = None  # pylint: disable=invalid-name
    box = None  # pylint: disable=invalid-name
    if args.pair:
        key = nacl.public.PrivateKey.generate()
        if args.name is not None:
            if os.path.exists(args.name):
                if args.public:
                    if os.path.getsize(args.name) > 0:
                        with open(args.name, 'r') as keyfile:
                            key = nacl.public.PrivateKey(keyfile.read().strip(), encoder=Base64Encoder)
                            print(key.public_key.encode(Base64Encoder).decode())
                            sys.exit(0)
                    else:
                        print('Empty file', file=sys.stderr)
                else:
                    print('Keyfile already exists!', file=sys.stderr)
            else:
                with open(args.name, 'w') as keyfile:
                    print(key.encode(Base64Encoder).decode(), file=keyfile)
                if args.public:
                    print(key.public_key.encode(Base64Encoder).decode())
        else:
            print(key.encode(Base64Encoder).decode())
            print(key.public_key.encode(Base64Encoder).decode())
    else:
        key = nacl.utils.random(nacl.secret.SecretBox.KEY_SIZE)
        if args.name is not None:
            if os.path.exists(args.name):
                if args.public:
                    with open(args.name, 'r') as keyfile:
                        print(keyfile.read().strip())
                    sys.exit(0)
                else:
                    print('Keyfile already exists!', file=sys.stderr)
                    sys.exit(1)
            else:
                with open(args.name, 'w') as keyfile:
                    print(key.encode(Base64Encoder).decode(), file=keyfile)
        else:
            print(Base64Encoder.encode(key).decode())
