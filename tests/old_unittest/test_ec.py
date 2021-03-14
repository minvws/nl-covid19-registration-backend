import unittest
from unittest.mock import patch
import os
import sys
import traceback
import tempfile
import queue
import nacl
import nacl.public
from nacl.encoding import Base64Encoder
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.model import Vaccination, AccountRequest
from app.harrie5.config import config


class TestEC(unittest.TestCase):
    def setUp(self):
        with open('harrie5.conf', 'r') as config_file:
            config.read_file(config_file)

        self.eckey = nacl.public.PrivateKey.generate()
        self.keyfile = tempfile.NamedTemporaryFile(mode='w', delete=False)
        with self.keyfile as key_f:
            key_f.write(self.eckey.encode(encoder=Base64Encoder).decode())
        self.test_queue = queue.Queue()
        self.error_queue = queue.Queue()

    def test_ec_key(self):
        text = 'This text will be encrypted'
        enc_box = nacl.public.SealedBox(self.eckey.public_key)
        encrypted = enc_box.encrypt(text.encode())
        dec_box = nacl.public.SealedBox(self.eckey)
        text_dec = dec_box.decrypt(encrypted)
        self.assertEqual(text_dec.decode(), text)

    def test_decrypt_vaccination(self):
        # Put private testing key in environment
        with patch.dict(config['DEFAULT'], {'ec_priv_key_file': self.keyfile.name}):
            # test text
            text = 'This text will be encrypted'
            # Create encrypted message
            enc_box = nacl.public.SealedBox(self.eckey.public_key)
            ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)
            message = Vaccination(1, self.errorQueue, '')
            message.rsa_decrypted = {'note': ciphertext.decode()}
            # put encrypted message on the queue
            self.test_queue.put(message)
            # Create the EC decryptor
            decryptor = DecryptEC(Vaccination, self.test_queue)
            try:
                # Get decoded message from the out_queue
                new_message = decryptor.out_queue.get(timeout=5)
            except queue.Empty:
                print('\n{}\n'.format('=' * 80), message.error, file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                print('\n{}\n'.format('=' * 80), file=sys.stderr)
                self.fail('No message on out_queue')
            # message id should be 1
            self.assertEqual(new_message.uuid, 1)
            # ec_decrypted should contain the decoded text
            self.assertEqual(new_message.ec_decrypted['note'], text)
            # Stop the thread
            self.test_queue.put('stop')
            decryptor.join()

    def test_decrypt_account_request(self):
        # Put private testing key in environment
        with patch.dict(config['DEFAULT'], {'ec_priv_key_file': self.keyfile.name}):
            # test text
            text = 'This text will be encrypted'
            # Create encrypted message
            enc_box = nacl.public.SealedBox(self.eckey.public_key)
            ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)
            message = AccountRequest(1, '', self.error_queue)
            message.rsa_decrypted = {
                'organisations': [
                    {'Not_this_one': ciphertext.decode(), 'expected_vaccinations': ciphertext.decode()},
                    {'empty': 'dict'},
                ]
            }
            # put encrypted message on the queue
            self.test_queue.put(message)
            # Create the EC decryptor
            decryptor = DecryptEC(AccountRequest, self.test_queue)
            try:
                # Get decoded message from the out_queue
                new_message = decryptor.out_queue.get(timeout=5)
            except queue.Empty:
                print('\n{}\n'.format('=' * 80), message.error, file=sys.stderr)
                traceback.print_exc(file=sys.stderr)
                print('\n{}\n'.format('=' * 80), file=sys.stderr)
                self.fail('No message on out_queue')
            # message id should be 1
            self.assertEqual(new_message.uuid, 1)
            # ec_decrypted should contain the decoded text
            self.assertEqual(new_message.ec_decrypted['organisations'][0]['expected_vaccinations'], text)
            # Stop the thread
            self.test_queue.put('stop')
            decryptor.join()

    def tearDown(self):
        os.unlink(self.keyfile.name)
