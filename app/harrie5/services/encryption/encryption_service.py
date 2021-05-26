import logging
import json
import queue
import base64
import hmac
import hashlib

from typing import Union
import requests
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
from app.harrie5.models.message import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.services.hsm import RetrieveHSMKey
from app.harrie5.config import config

class EncryptionService():  # pylint: disable=too-many-instance-attributes,too-few-public-methods
    def __init__(self):
        # Static hash key for more entropy
        self.hashkey = config['DEFAULT']['static_hash_key'].encode()

    def decrypt(self, payload: str):
        # Get encryption key
        # Privacy fields are grouped in payload JSON string and then encrypted
        keyid, key = RetrieveHSMKey().retrieve_rawkey(filename='encrypt_key_file')
        box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)
        nonce = Base64Encoder.decode(payload['nonce'])
        if payload['keyid'] != keyid:
            raise "cannot decrypt; mismatching keyid"
        decrypted_json = box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        return json.loads(decrypted_json)
        
    def get_hash(self, data):
        return hmac.new(self.hashkey, msg = bytes(data , 'utf8'), digestmod = hashlib.sha256).hexdigest().upper()

    def encrypt_with_pubkey(self, pubkey, data):
        seal = nacl.public.SealedBox(nacl.public.PublicKey(pubkey, encoder=Base64Encoder))
        return base64.b64encode(seal.encrypt(str(data).encode('ascii'))).decode("ascii")

    # Not the nicest place for a simple get request
    def get_pubkey(self, uri):
        print(uri)
        res = requests.get(uri)
        if res.status_code != 200:
            raise Exception("invalid response: " + str(res.status_code))
        return json.loads(res.content)['data']