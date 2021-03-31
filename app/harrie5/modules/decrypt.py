import logging
import json
import queue
from typing import Union
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
from app.harrie5.model import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.services.hsm import RetrieveHSMKey


class Decrypt(HarrieThread):  # pylint: disable=too-many-instance-attributes,too-few-public-methods
    def __init__(self, cls: Message,
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        self.error_queue = error_queue
        # Get encryption key
        self.keyid, self.key = RetrieveHSMKey.get_instance().retrieve_rawkey(filename='encrypt_key_file')
        self.box = nacl.secret.SecretBox(self.key.encode(), encoder=Base64Encoder)
        # Static hash key for more entropy
        self.hashkey = cls.config['static_hash_key'].encode()
        self.start()

    def process(self, message: Message):
        logging.debug('msg#%s Decrypt privacy fields', message.uuid)
        # Privacy fields are grouped in payload JSON string and then encrypted
        payload = message.payload
        nonce = Base64Encoder.decode(payload['nonce'])
        if payload['keyid'] != self.keyid:
            raise "cannot decrypt; mismatching keyid"
        decrypted_json = self.box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        decrypted_fields = json.loads(decrypted_json)
        message.decrypted = decrypted_fields
