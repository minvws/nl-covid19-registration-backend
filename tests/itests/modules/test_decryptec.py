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
from app.harrie5.config import config


QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])


@pytest.fixture
def db_key():
    return b64encode(urandom(32)).decode('ASCII')


@pytest.fixture
def ec_key(db_key):  # pylint: disable=redefined-outer-name
    return PrivateKey(db_key, Base64Encoder)


@pytest.fixture
def db_keyid(db_key):  # pylint: disable=redefined-outer-name
    return nacl.hash.blake2b('{}'.format(db_key).encode(), encoder=Base64Encoder).hex()[:32]


@pytest.fixture
def vaccination_decryptor(db_key):  # pylint: disable=redefined-outer-name
    call(["python", "-m", "tools.create_hsm_key", db_key])
    # Create the EC decryptor
    test_queue = queue.Queue(QUEUE_LIMIT)
    decryptec = DecryptEC(Vaccination, test_queue)
    yield decryptec

    call(["python", "-m", "tools.delete_hsm_key", db_key, '--quiet'])
    decryptec.stop()
    decryptec.join()


def test_with_hsm_key_and_keyid(ec_key, vaccination_decryptor, db_keyid):  # pylint: disable=redefined-outer-name
    # test text
    text = 'This text will be encrypted'
    # Create encrypted message
    enc_box = nacl.public.SealedBox(ec_key.public_key)
    ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

    error_queue = queue.Queue()
    message = Vaccination(1, error_queue, {'client_keyid': db_keyid})
    message.rsa_decrypted = {'note': ciphertext.decode()}
    vaccination_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['note'] == text


def test_with_hsm_key_and_wrong_keyid(ec_key, vaccination_decryptor):  # pylint: disable=redefined-outer-name
    # test text
    text = 'This text will be encrypted'
    # Create encrypted message
    enc_box = nacl.public.SealedBox(ec_key.public_key)
    ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

    error_queue = queue.Queue()
    message = Vaccination(1, error_queue, {'client_keyid': 'wrong'})
    message.rsa_decrypted = {'note': ciphertext.decode()}
    vaccination_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['note'] == text


def test_with_hsm_key_and_base64_keyid(ec_key, vaccination_decryptor, db_keyid):  # pylint: disable=redefined-outer-name
    # test text
    text = 'This text will be encrypted'
    # Create encrypted message
    enc_box = nacl.public.SealedBox(ec_key.public_key)
    ciphertext = enc_box.encrypt(text.encode(), encoder=Base64Encoder)

    error_queue = queue.Queue()
    message = Vaccination(1, error_queue, {'client_keyid': b64encode(decode(db_keyid, 'hex'))})
    message.rsa_decrypted = {'note': ciphertext.decode()}
    vaccination_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['note'] == text
