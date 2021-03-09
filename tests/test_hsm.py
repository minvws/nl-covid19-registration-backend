from os.path import isfile
from binascii import a2b_base64
from unittest import TestCase, skipIf
from threading import Thread
from multiprocessing import Process

from pkcs11 import lib
from Crypto.Util.asn1 import DerSequence
from Crypto.PublicKey.RSA import import_key
from Crypto.Cipher import PKCS1_v1_5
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
        
        self.serial = hex(load_pem_x509_certificate(self.certificate.encode("ASCII"), default_backend()).serial_number)[2:].upper()

        self.harriecrypto = HarrieCrypto()

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt(self):
        """tests if decryption can be done at all"""
        plaintext = b"test string"
        encrypted_data = PKCS1_v1_5.new(self.key).encrypt(plaintext)
        decrypted = self.harriecrypto.decrypt({self.serial: encrypted_data})
        self.assertTrue(plaintext == decrypted)

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt_threads(self):
        threads=[]
        for x in 1,2,3,4,5:
            thread = Thread(target=self.test_decrypt, name='thread%i' % x, args=())
            threads.append(thread)
            thread.start()
        for x in threads:
            print("thread join", x)
            x.join()
        print("done joining threads")

        procs=[]
        for x in 1,2,3,4,5:
            proc = Process(target=self.test_decrypt, name='proc%i' % x, args=())
            procs.append(proc)
            proc.start()
        for x in procs:
            print("proc join", x)
            x.join()
        print("done joining")

    @skipIf(not isfile('ontvanger.pem'), "ontvanger.pem not found, cannot run test.")
    def test_decrypt_keeps_working(self):
        """Tests if the decryption engine is still running after it has been sent a broken request"""
        self.test_decrypt();
        try:
            self.harriecrypto.decrypt({"nonexistent serial": "undecodable data"})
            # Test we do not reach this statement after the error throw
            self.assertFalse(True)
        except KeyError:
            # mark we actually got a KeyError as expected
            self.assertTrue(True)
        self.test_decrypt();
