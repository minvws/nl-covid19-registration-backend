import os
import unittest
from unittest.mock import patch
from app.harrie5.modules.decryptsmime import DecryptSMIME

from app.harrie5.model import Message
import sys
import queue
import json
import logging
from base64 import b64decode
from Crypto.Cipher import AES  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.

from app.harrie5.config import config


AESKEY = b'kZXbqaiNff2SGmal+FmHbzDHg22nZm8VM5PSiVZgk98='
IV = b'7kO9C18UtW7v1kQqqsy1bg=='
AES_VALUE = AES.new(b64decode(AESKEY), AES.MODE_CBC, b64decode(IV))

logging.basicConfig(level=getattr(logging, config['main']['loglevel']), format=config['main']['logformat'])

logging.getLogger("zeep").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)


class TestSMIME(unittest.TestCase):
    def setUp(self):
        with open('harrie5.conf', 'r') as f:
            config.read_file(f)

        self.testQueue = queue.Queue()
        self.errorQueue = queue.Queue()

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
        message = Message(ciphertext['id'], ciphertext, self.errorQueue)
        # put encrypted message on the queue
        self.testQueue.put(message)
        # Create the RSA decryptor
        decryptor = DecryptSMIME(self.testQueue)
        try:
            # Get decoded message from the out_queue
            newMessage = decryptor.out_queue.get(timeout=5)
        except queue.Empty:
            print('\n{}\n\n'.format('=' * 80), message.error, file=sys.stderr)
            print(message.exception, file=sys.stderr)
            print('\n{}\n\n'.format('=' * 80), file=sys.stderr)
            self.fail('No message on out_queue')
        # message id should be equal
        self.assertEqual(newMessage.uuid, ciphertext['id'])
        # rsa_decrypted should contain key 'bsn'
        self.assertTrue('bsn' in newMessage.rsa_decrypted)
        # Stop the thread
        self.testQueue.put('stop')
        decryptor.join()

    def tearDown(self):
        pass
