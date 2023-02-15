import copy
import logging
import json
import queue
from typing import Union

import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder

from app.harrie5.models.message import Message
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey

from .thread import HarrieThread


class Encrypt(HarrieThread):  # pylint: disable=too-many-instance-attributes
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Get encryption key
        self.keyid, self.key = RetrieveHSMKey().retrieve_rawkey(filename='encrypt_key_file')
        self.box = nacl.secret.SecretBox(self.key.encode(), encoder=Base64Encoder)
        # Static hash key for more entropy
        self.hashkey = cls.config['static_hash_key'].encode()
        # Get fields that should be stored encrypted
        self.encrypted_fields = cls.get_fields('encrypt_fields')
        if cls == Vaccination:
            self.encrypted_sedula_fields = cls.get_fields('enc_sedula_fields')
        self.target_digest = cls.config['enc_digest_name']
        self.target_blob = cls.config['enc_blob_name']
        self.target_orig = cls.config['enc_original_payload']
        self.start()

    def _create_payload(self, message, values):
        payload = {}
        for field in values:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            payload[field] = value

        return payload

    def _get_bsn_payload(self, message):
        return self._create_payload(message, self.encrypted_fields)

    def _get_sedula_payload(self, message):
        return self._create_payload(message, self.encrypted_sedula_fields)

    def get_payload(self, message):

        if message.type_of_identification == 'bsn' or message.type_of_identification == 'dossier_vaccination':
            return self._get_bsn_payload(message)

        if message.type_of_identification == 'no-opt-in' or message.type_of_identification == 'bescas':
            payload = self._get_bsn_payload(message)
            # If we are working with some form of anonymity we do not want the digest to be blocking.
            # We guarantee the uniqueness of bescas and no-opt-in:
            payload['uuid'] = getattr(message, 'external_id')
            return payload

        if message.type_of_identification == 'sedula':
            return self._get_sedula_payload(message)

        if isinstance(message, Vaccination):
            # This should not be possible.
            raise ValueError(
                'Type of identification: {} is unknown. Please provide a valid type.'.format(
                    message.type_of_identification
                )
            )  # pylint: disable=line-too-long

        # Default behavior, to make sure all streams work with encrypt_fields config setting.
        return self._create_payload(message, self.encrypted_fields)

    def process(self, message: Message):
        logging.debug('msg#%s Encrypt privacy fields', message.uuid)
        # Privacy fields are grouped in payload JSON string and then encrypted
        payload = self.get_payload(message)
        digest_data = copy.deepcopy(payload)
        if 'datetime' in digest_data:
            digest_data.pop('datetime')

        encoded_payload = json.dumps(payload).encode()
        encoded_digest = json.dumps(digest_data).encode()
        # Create a hash
        setattr(message, self.target_digest, nacl.hash.blake2b(encoded_digest, key=self.hashkey).decode())
        # Encrypt payload
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        # Create encrypted data, contains both cipher and nonce
        enc_data = self.box.encrypt(encoded_payload, nonce, encoder=Base64Encoder)
        nonce = enc_data.nonce.decode()
        ctext = enc_data.ciphertext.decode()
        # save the original payload
        setattr(message, self.target_orig, json.dumps(message.payload))
        # Create the encrypted payload
        setattr(message, self.target_blob, json.dumps({'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid}))
