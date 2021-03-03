#!/usr/bin/env python3

import pkcs11
import sys
import os
import json
import codecs

import nacl.hash
from nacl.encoding import Base64Encoder

dbkey = sys.argv[1]
label = nacl.hash.blake2b('{}'.format(dbkey).encode(), encoder=Base64Encoder).hex()[:32]

print("{}".format(label))
sys.exit(0)
