#!/usr/bin/python3
# Voorbeeld: PKCS_MODULE=/usr/lib64/pkcs11/libsofthsm2.so \\
# HSM_SLOT_LABEL='Label' USERPIN=1234 python3 hsm.py  ~/voor_mendel.txt
import os
import sys
import pprint
import pkcs11
import asn1crypto.cms
import asn1crypto.pem
from Crypto.Cipher import AES  # nosec we gebruiken wel die nieuwe

bla = open(sys.argv[1], 'r').read().encode('ascii')
asn1crypto.pem.detect(bla)
_, _, der_bytes = asn1crypto.pem.unarmor(bla)
asn1obj = asn1crypto.cms.ContentInfo()
cms = asn1obj.load(der_bytes)
cont = cms['content']
ct = cms['content_type']
serial = cont.native['recipient_infos'][0]['rid']['serial_number']
serial = "{:040X}".format(serial)  # pylint: disable=invalid-name
pprint.pprint(ct.native)
pprint.pprint(cont.native)
enckey = cont.native['recipient_infos'][0]['encrypted_key']

lib = pkcs11.lib(os.environ['PKCS_MODULE'])
token = lib.get_token(token_label=os.getenv('HSM_SLOT_LABEL'))
session = token.open(user_pin=os.getenv('USERPIN'), rw=False)
os.unsetenv('USERPIN')

priv = list(
    session.get_objects(attrs={pkcs11.Attribute.LABEL: serial, pkcs11.Attribute.CLASS: pkcs11.ObjectClass.PRIVATE_KEY})
)[0]

aeskey = priv.decrypt(enckey, mechanism=pkcs11.Mechanism.RSA_PKCS)
eci = 'encrypted_content_info'  # pylint: disable=invalid-name
cea = 'content_encryption_algorithm'  # pylint: disable=invalid-name
iv = cont.native[eci][cea]['parameters']
message = cont.native[eci]['encrypted_content']
cipher = AES.new(aeskey, AES.MODE_CBC, iv)
print("============================")
padded = cipher.decrypt(message)
padlen = padded[-1]
decrypted = padded[:-padlen]
print(decrypted)
