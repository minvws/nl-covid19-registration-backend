import unittest
from unittest.mock import patch
import sys
import os

from base64 import b64decode
import logging
import queue
import json

from Crypto.Cipher import AES  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.

from app.harrie5.config import config
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.models.message import Message


AESKEY = b'kZXbqaiNff2SGmal+FmHbzDHg22nZm8VM5PSiVZgk98='
IV = b'7kO9C18UtW7v1kQqqsy1bg=='
AES_VALUE = AES.new(b64decode(AESKEY), AES.MODE_CBC, b64decode(IV))

logging.basicConfig(level=getattr(logging, config['main']['loglevel']), format=config['main']['logformat'])

logging.getLogger("zeep").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)


class TestSMIME(unittest.TestCase):
    def setUp(self):
        with open('harrie5.conf', 'r') as config_file:
            config.read_file(config_file)

        self.test_queue = queue.Queue()
        self.error_queue = queue.Queue()

    @patch('app.harrie5.modules.decryptsmime.HSM')
    @patch('Crypto.Cipher.AES.new')
    @unittest.skipIf(not os.path.isfile('test.msg'), "test.msg not found, cannot run test.")
    def test_decrypt_smime_message(self, mock_aes, mock_hsm):
        mock_aes.return_value = AES_VALUE
        mock_hsm().__enter__().priv.decrypt.return_value = ''
        # Setup environment
        with open('test.msg', 'r') as infile:
            ciphertext = json.load(infile)
        # Create encrypted message
        message = Message(ciphertext['id'], self.error_queue, ciphertext)
        # put encrypted message on the queue
        self.test_queue.put(message)
        out_queue = queue.Queue()
        # Create the RSA decryptor
        decryptor = DecryptSMIME(self.test_queue, out_queue)
        try:
            # Get decoded message from the out_queue
            new_message = out_queue.get(timeout=5)
        except queue.Empty:
            print('\n{}\n\n'.format('=' * 80), message.error, file=sys.stderr)
            print(message.exception, file=sys.stderr)
            print('\n{}\n\n'.format('=' * 80), file=sys.stderr)
            self.fail('No message on out_queue')
        # message id should be equal
        self.assertEqual(new_message.uuid, ciphertext['id'])
        # rsa_decrypted should contain key 'bsn'
        self.assertTrue('bsn' in new_message.rsa_decrypted)
        # Stop the thread
        self.test_queue.put('stop')
        decryptor.join()

    def tearDown(self):
        pass
