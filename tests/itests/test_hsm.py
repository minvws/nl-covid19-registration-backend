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

        # ontvanger.pem has the (simulated) utimaco certificate
        with open('ontvanger.pem', 'r') as open_file:
            certificate = open_file.read()
        self.utimacokey = import_key(certificate)
        _, _, der_bytes = unarmor(certificate.encode('ASCII'))
        cert = Certificate.load(der_bytes)
        self.utimacoserial = '{:040X}'.format(cert.serial_number)

        # yubi.pem has the (simulated) yubikey certificate
        with open('yubi.pem', 'r') as open_file:
            certificate = open_file.read()
        self.yubikey = import_key(certificate)
        _, _, der_bytes = unarmor(certificate.encode('ASCII'))
        cert = Certificate.load(der_bytes)
        self.yubiserial = '{:040X}'.format(cert.serial_number)

        # set up config to use the simulated environment
        config.set('DEFAULT', 'hsm_slot_label', 'token')
        config.set('DEFAULT', 'hsm_pkcs_module', '/usr/lib/softhsm/libsofthsm2.so')
        config.set('DEFAULT', 'yubi_slot_label', 'yubiemulator')
        config.set('DEFAULT', 'yubi_pkcs_module', '/usr/lib/softhsm/libsofthsm2.so')
        config.set('DEFAULT', 'yubi_key_serial', self.yubiserial)

        self.harriecrypto = HarrieCrypto()

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt(self):
        """tests if decryption can be done at all with both the utimaco and backup yubikey"""
        plaintext = b"test string"

        encrypted_data = PKCS1_v1_5.new(self.utimacokey).encrypt(plaintext)
        self.assertTrue(encrypted_data != plaintext)
        decrypted = self.harriecrypto.decrypt({self.utimacoserial: encrypted_data})
        self.assertTrue(plaintext == decrypted)

        encrypted_data = PKCS1_v1_5.new(self.yubikey).encrypt(plaintext)
        self.assertTrue(encrypted_data != plaintext)
        decrypted = self.harriecrypto.decrypt({self.yubiserial: encrypted_data})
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
        with self.assertRaises(Exception):
            self.harriecrypto.decrypt({"nonexistent serial": "undecodable data"})
        self.test_decrypt()
