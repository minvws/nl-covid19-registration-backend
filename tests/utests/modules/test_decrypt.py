import json
from uuid import uuid4
from queue import Queue
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder

import pytest
from app.harrie5.models.message import Message
from app.harrie5.models.inspectionrequest import InspectionRequest
from app.harrie5.services.hsm import RetrieveHSMKey
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.config import config

@pytest.fixture
def decryptor(eckeyfile):
    orig = config['DEFAULT']['encrypt_key_file']
    config['DEFAULT']['encrypt_key_file'] = eckeyfile.name
    thread = Decrypt(InspectionRequest, Queue(), Queue(), Queue())
    yield thread
    thread.stop()
    config['DEFAULT']['encrypt_key_file'] = orig

@pytest.fixture
def rnonce():
    nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
    return nonce

def encrypt_payload(data, nonce):
    keyid, key = RetrieveHSMKey().retrieve_rawkey(filename='encrypt_key_file')
    box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)
    enc_data = box.encrypt(json.dumps(data).encode(), nonce, encoder=Base64Encoder)
    nonce = enc_data.nonce.decode()
    ctext = enc_data.ciphertext.decode()
    test_json = json.dumps(ctext)
    payload = {
        'nonce': nonce,
        'ctext': test_json,
        'keyid': keyid
    }
    return payload

# pylint: disable=redefined-outer-name
def test_keyid_mismatch(decryptor, rnonce):
    payload = {
        "nonce": Base64Encoder.encode(rnonce),
        "keyid": "afakekeyid"
    }
    msg = Message(uuid4(), Queue(), payload)
    with pytest.raises(Exception):
        decryptor.process(msg)

# pylint: disable=redefined-outer-name
def test_decrypt(decryptor, rnonce):
    random_uuid = str(uuid4())
    test_data = {
        'test': random_uuid
    }
    payload = encrypt_payload(test_data, rnonce)
    msg = Message(uuid4(), Queue(), payload)
    decryptor.process(msg)
    assert msg.decrypted == test_data
