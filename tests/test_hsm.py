from os.path import isfile
from binascii import a2b_base64
from unittest import TestCase, skipIf

from pkcs11 import lib
from Crypto.Util.asn1 import DerSequence  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.
from Crypto.PublicKey.RSA import import_key  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.
from Crypto.Cipher import PKCS1_v1_5  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.
# TODO: Do this yourself or with cryptodome/asn1crypto rather then in yet another crypto library
from cryptography.x509 import load_pem_x509_certificate
from cryptography.hazmat.backends import default_backend

from app.harrie5.config import config
from app.harrie5.plugins.hsm import HarrieCrypto

class hsm_tester(TestCase):
    def setUp(self):
        with open('harrie5.conf', 'r') as open_file:
            config.read_file(open_file)

        with open('ontvanger.pem', 'r') as open_file:
            self.certificate = open_file.read()

        self.key = import_key(self.certificate)

        self.serial = hex(load_pem_x509_certificate(self.certificate.encode("ASCII"),
                                                    default_backend()).serial_number)[2:].upper()

        self.harriecrypto = HarrieCrypto()

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt(self):
        plaintext = b"test string"
        encrypted_data = PKCS1_v1_5.new(self.key).encrypt(plaintext)
        decrypted = self.harriecrypto.decrypt({self.serial: encrypted_data})
        self.assertTrue(plaintext == decrypted)
