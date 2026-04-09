from base64 import b64encode

import queue

import pytest

import nacl
import nacl.public
from nacl.encoding import Base64Encoder

from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.models.accountrequest import AccountRequest
from app.harrie5.services.hsm.retrievehsmkey import get_key_id_from_private_key, RetrieveHSMKey
from app.harrie5.config import config

QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])


# pylint: disable=unused-argument
def mock_get_all_keys(self, *args, **kwargs):
    keyid, key = self.rawkey_from_file(filename_ini_value='ec_priv_key_file')
    return {keyid: key}


@pytest.fixture
def vaccination_decryptor(mocker, eckeyfile):
    mocker.patch.dict(config['DEFAULT'], {'ec_priv_key_file': eckeyfile.name})
    mocker.patch.object(RetrieveHSMKey, 'get_all_keys', mock_get_all_keys)

    test_queue = queue.Queue(QUEUE_LIMIT)
    decrypt_ec = DecryptEC(Vaccination, test_queue)

    yield decrypt_ec
    decrypt_ec.stop()
    decrypt_ec.join()


@pytest.fixture
def account_decryptor(mocker, eckeyfile):
    mocker.patch.dict(config['DEFAULT'], {'ec_priv_key_file': eckeyfile.name})
    mocker.patch.object(RetrieveHSMKey, 'get_all_keys', mock_get_all_keys)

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
    message.keyid_client = get_key_id_from_private_key(
        b64encode(eckey._private_key)  # pylint: disable=protected-access
    )

    account_decryptor.process(message)

    # ec_decrypted should contain the decoded text
    assert message.ec_decrypted['organisations'][0]['expected_vaccinations'] == text
