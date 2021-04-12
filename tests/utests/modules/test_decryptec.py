from unittest.mock import patch
from base64 import b64encode
from os import urandom
import queue
import nacl
import nacl.public

import pytest
from unittest import TestCase

from nacl.encoding import Base64Encoder
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.models.accountrequest import AccountRequest
from app.harrie5.config import config


QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])

from tools.create_hsm_key import create_hsm_dbkey
from tools.delete_hsm_key import delete_hsm_dbkey

class test_eckey_with_keyid(TestCase):
    def setUp(self):
        self.dbkey = b64encode(urandom(32)).decode('utf-8')
        create_hsm_dbkey(self.dbkey, debug=False)
        self.eckey = nacl.public.PrivateKey(self.dbkey, Base64Encoder)
        self.key_id = nacl.hash.blake2b('{}'.format(self.dbkey).encode(), encoder=Base64Encoder).hex()[:32]

    def test_with_hsm_key_and_keyid(self):
        # test text
        text = 'This text will be encrypted'
        # Create encrypted message
        enc_box = nacl.public.SealedBox(self.eckey.public_key)
        ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

        error_queue = queue.Queue()
        message = Vaccination(1, error_queue, {'client_keyid': self.key_id})
        message.rsa_decrypted = {'note': ciphertext.decode()}

        # Create the EC decryptor
        test_queue = queue.Queue(QUEUE_LIMIT)
        DecryptEC(Vaccination, test_queue).process(message)

        # ec_decrypted should contain the decoded text
        assert message.ec_decrypted['note'] == text
        

    def tearDown(self):
        delete_hsm_dbkey(self.dbkey, debug=False)



@pytest.fixture
def vaccination_decryptor(eckeyfile):
    with patch.dict(config['DEFAULT'], {'ec_priv_key_file': eckeyfile.name}):
        test_queue = queue.Queue(QUEUE_LIMIT)
        decrypt_ec = DecryptEC(Vaccination, test_queue)

    yield decrypt_ec
    decrypt_ec.stop()

@pytest.fixture
def account_decryptor(eckeyfile):
    with patch.dict(config['DEFAULT'], {'ec_priv_key_file': eckeyfile.name}):
        test_queue = queue.Queue(QUEUE_LIMIT)
        decrypt_ec = DecryptEC(AccountRequest, test_queue)

    yield decrypt_ec
    decrypt_ec.stop()

def test_ec_key(eckey):
    text = 'This text will be encrypted'
    enc_box = nacl.public.SealedBox(eckey.public_key)
    encrypted = enc_box.encrypt(text.encode())
    dec_box = nacl.public.SealedBox(eckey)
    text_dec = dec_box.decrypt(encrypted)

    assert text_dec.decode() == text

# pylint: disable=redefined-outer-name
def test_decrypt_vaccination(vaccination_decryptor, eckey):
    # test text
    text = 'This text will be encrypted'
    # Create encrypted message
    enc_box = nacl.public.SealedBox(eckey.public_key)
    ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

    error_queue = queue.Queue()
    message = Vaccination(1, error_queue, {})
    message.rsa_decrypted = {'note': ciphertext.decode()}

    # Create the EC decryptor
    vaccination_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['note'] == text

# pylint: disable=redefined-outer-name
def test_decrypt_account_request(account_decryptor, eckey):
    # test text
    text = 'This text will be encrypted'
    # Create encrypted message
    enc_box = nacl.public.SealedBox(eckey.public_key)
    ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

    error_queue = queue.Queue()
    message = AccountRequest(1, error_queue, {})
    message.rsa_decrypted = {
        'organisations': [
            {'Not_this_one': ciphertext.decode(), 'expected_vaccinations': ciphertext.decode()},
            {'empty': 'dict'},
        ]
    }

    account_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['organisations'][0]['expected_vaccinations'] == text
