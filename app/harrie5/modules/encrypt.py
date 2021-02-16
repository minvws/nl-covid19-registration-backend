import logging
import json
import queue
from typing import Union
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
from app.harrie5.model import Message
from .thread import HarrieThread



class Encrypt(HarrieThread):  # pylint: disable=too-many-instance-attributes
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Get encryption key
        keyfile = cls.config['encrypt_key_file']
        try:
            with open(keyfile, 'r') as infile:
                self.key = infile.read().strip()
        except IOError as error:
            raise Exception('Fatal: encrypt_key file could not be read. Aborting.') from error
        self.keyid = nacl.hash.blake2b(self.key.encode(), encoder=Base64Encoder).decode()
        self.box = nacl.secret.SecretBox(self.key.encode(), encoder=Base64Encoder)
        # Static hash key for more entropy
        self.hashkey = cls.config['static_hash_key'].encode()
        # Get fields that should be stored encrypted
        self.encrypted_fields = cls.get_fields('encrypt_fields')
        self.target_digest = cls.config['enc_digest_name']
        self.target_blob = cls.config['enc_blob_name']
        self.target_orig = cls.config['enc_original_payload']
        self.start()

    def process(self, message: Message):
        logging.debug('msg#%s Encrypt privacy fields', message.uuid)
        # Privacy fields are grouped in payload JSON string and then encrypted
        payload = {}
        for field in self.encrypted_fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            payload[field] = value
        payload = json.dumps(payload).encode()
        # Create a hash
        setattr(message, self.target_digest, nacl.hash.blake2b(payload, key=self.hashkey).decode())
        # Encrypt payload
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        # Create encrypted data, contains both cipher and nonce
        enc_data = self.box.encrypt(payload, nonce, encoder=Base64Encoder)
        nonce = enc_data.nonce.decode()
        ctext = enc_data.ciphertext.decode()
        # save the original payload
        setattr(message, self.target_orig, json.dumps(message.payload))
        # Create the encrypted payload
        setattr(message, self.target_blob, json.dumps({'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid}))
