from os.path import isfile
from unittest import TestCase, skipIf
from threading import Thread
from multiprocessing import Process

from asn1crypto.x509 import Certificate
from asn1crypto.pem import unarmor
from Crypto.PublicKey.RSA import import_key  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.
from Crypto.Cipher import PKCS1_v1_5  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.

from app.harrie5.config import config
from app.harrie5.plugins.hsm import HarrieCrypto

class HardwareSecurityModuleTester(TestCase):
    def setUp(self):
        with open('harrie5.conf', 'r') as open_file:
            config.read_file(open_file)

        with open('ontvanger.pem', 'r') as open_file:
            self.certificate = open_file.read()
        self.key = import_key(self.certificate)
        _, _, der_bytes = unarmor(self.certificate.encode('ASCII'))
        cert = Certificate.load(der_bytes)
        self.serial = '{:040X}'.format(cert.serial_number)

        self.harriecrypto = HarrieCrypto()

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt(self):
        """tests if decryption can be done at all"""
        plaintext = b"test string"
        encrypted_data = PKCS1_v1_5.new(self.key).encrypt(plaintext)
        self.assertTrue(encrypted_data != plaintext)
        decrypted = self.harriecrypto.decrypt({self.serial: encrypted_data})
        self.assertTrue(plaintext == decrypted)

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt_threads(self):
        threads=[]
        for threadno in 1,2,3,4,5:
            thread = Thread(target=self.test_decrypt, name='thread%i' % threadno, args=())
            threads.append(thread)
            thread.start()
        for thread in threads:
            thread.join()

        procs=[]
        for procno in 1,2,3,4,5:
            proc = Process(target=self.test_decrypt, name='proc%i' % procno, args=())
            procs.append(proc)
            proc.start()
        for proc in procs:
            proc.join()

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt_keeps_working(self):
        """Tests if the decryption engine is still running after it has been sent a broken request"""
        self.test_decrypt()
        try:
            self.harriecrypto.decrypt({"nonexistent serial": "undecodable data"})
            # Test we do not reach this statement after the error throw
            self.assertFalse(True)  # pylint: disable=redundant-unittest-assert
        except KeyError:
            # this should happen, no problem
            pass
        self.test_decrypt()
