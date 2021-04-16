from unittest import TestCase
from unittest.mock import patch

from base64 import b64encode

from os import urandom
import queue

from subprocess import call

from codecs import decode
import pytest

import nacl
import nacl.public
from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey

from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.models.accountrequest import AccountRequest
from app.harrie5.services.hsm.retrievehsmkey import get_key_id_from_private_key
from app.harrie5.config import config


QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])

class TestECKeyWithKeyId(TestCase):
    def setUp(self):
        self.dbkey = b64encode(urandom(32)).decode('ASCII')
        call(["python", "-m", "tools.create_hsm_key", self.dbkey])
        self.eckey = PrivateKey(self.dbkey, Base64Encoder)
        self.key_id = nacl.hash.blake2b('{}'.format(self.dbkey).encode(), encoder=Base64Encoder).hex()[:32]
        # Create the EC decryptor
        self.test_queue = queue.Queue(QUEUE_LIMIT)
        self.decryptec = DecryptEC(Vaccination, self.test_queue)

    def test_with_hsm_key_and_keyid(self):
        # test text
        text = 'This text will be encrypted'
        # Create encrypted message
        enc_box = nacl.public.SealedBox(self.eckey.public_key)
        ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

        error_queue = queue.Queue()
        message = Vaccination(1, error_queue, {'client_keyid': self.key_id})
        message.rsa_decrypted = {'note': ciphertext.decode()}
        self.decryptec.process(message)

        # ec_decrypted should contain the decoded text
        assert message.ec_decrypted['note'] == text

    def test_with_hsm_key_and_wrong_keyid(self):
        # test text
        text = 'This text will be encrypted'
        # Create encrypted message
        enc_box = nacl.public.SealedBox(self.eckey.public_key)
        ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

        error_queue = queue.Queue()
        message = Vaccination(1, error_queue, {'client_keyid': 'wrong'})
        message.rsa_decrypted = {'note': ciphertext.decode()}
        self.decryptec.process(message)

        # ec_decrypted should contain the decoded text
        assert message.ec_decrypted['note'] == text

    def test_with_hsm_key_and_base64_keyid(self):
        # test text
        text = 'This text will be encrypted'
        # Create encrypted message
        enc_box = nacl.public.SealedBox(self.eckey.public_key)
        ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

        error_queue = queue.Queue()
        message = Vaccination(1, error_queue, {'client_keyid': b64encode(decode(self.key_id, 'hex'))})
        message.rsa_decrypted = {'note': ciphertext.decode()}
        self.decryptec.process(message)

        # ec_decrypted should contain the decoded text
        assert message.ec_decrypted['note'] == text

    def tearDown(self):
        call(["python", "-m", "tools.delete_hsm_key", self.dbkey, '--quiet'])
        self.decryptec.stop()
        self.decryptec.join()



@pytest.fixture
def vaccination_decryptor(eckeyfile):
    with patch.dict(config['DEFAULT'], {'ec_priv_key_file': eckeyfile.name}):
        test_queue = queue.Queue(QUEUE_LIMIT)
        decrypt_ec = DecryptEC(Vaccination, test_queue)

    yield decrypt_ec
    decrypt_ec.stop()
    decrypt_ec.join()

@pytest.fixture
def account_decryptor(eckeyfile):
    with patch.dict(config['DEFAULT'], {'ec_priv_key_file': eckeyfile.name}):
        test_queue = queue.Queue(QUEUE_LIMIT)
        decrypt_ec = DecryptEC(AccountRequest, test_queue)

    yield decrypt_ec
    decrypt_ec.stop()
    decrypt_ec.join()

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
    message.keyid_client = get_key_id_from_private_key(b64encode(eckey._private_key)) # pylint: disable=protected-access

    account_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['organisations'][0]['expected_vaccinations'] == text
