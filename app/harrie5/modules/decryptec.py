from typing import Union
from copy import deepcopy
import queue
import logging
from base64 import b64decode
from codecs import encode
import nacl
import nacl.public
from nacl.exceptions import CryptoError
from nacl.encoding import Base64Encoder
from app.harrie5.models.message import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.utils.magic import rewrite_key
from app.harrie5.services.hsm import RetrieveHSMKey


class DecryptEC(HarrieThread):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None],
                 outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        self.retrievehsmkey = RetrieveHSMKey()
        keys = self.retrievehsmkey.get_all_keys()
        self.boxes = {}
        for key_id, rawkey in keys.items():
            key = nacl.public.PrivateKey(rawkey, encoder=Base64Encoder)
            self.boxes[key_id] = nacl.public.SealedBox(key)

        self.encrypted_blob = cls.config.get('ec_encrypted_blob',
                                             fallback='rsa_decrypted')
        self.decrypted_blob = cls.config.get('ec_decrypted_blob',
                                             fallback='ec_decrypted')
        self.encrypted_fields = cls.get_fields('decrypt_fields')
        self.start()

    @classmethod
    def decrypt(cls, value, boxes, key_id=None):
        if len(value) < 16:
            # Size of encrypted value can never be shorter
            # than HMAC. This field is unencrypted.
            # TODO: Now missing fieldname and message-id, needs fix?
            logging.warning('Field unencrypted')
            return value
        if key_id is not None:
            if len(key_id) < 50:  # KeyID length implies this is base64, change to hex
                key_id = encode(b64decode(key_id))
            if not isinstance(key_id, str):
                key_id = key_id.decode('ASCII')
            try:
                value_decrypted = boxes[key_id].decrypt(value, encoder=Base64Encoder)
                return value_decrypted.decode() \
                    if isinstance(value_decrypted, bytes) \
                    else value_decrypted
            except (CryptoError, KeyError):
                logging.warning("Tried to decrypt a message using the wrong key_id. "
                                "This means somewhere it has been encrypted using a "
                                "different key_id as defined in the Message, "
                                "decrypting will be attempted with all available keys")
                logging.debug("key_id: %s", key_id)
                logging.debug("available keys: %s", boxes.keys())
        else:
            logging.warning("Message did not come with a key_id attached, "
                            "decrypting will be attempted with all available keys")

        for _, box in boxes.items():
            try:
                value_decrypted = box.decrypt(value, encoder=Base64Encoder)
                return value_decrypted.decode() \
                    if isinstance(value_decrypted, bytes) \
                    else value_decrypted
            except CryptoError:
                continue
        raise CryptoError('Could not find a key to decode message with')

    def process(self, message: Message):
        """EC decrypt the EC encrypted fields in message"""
        if message.is_ec_encrypted and not message.is_rsa_encrypted:
            rewrite = True
            if self.decrypted_blob != self.encrypted_blob:
                rewrite = False
                setattr(message, self.decrypted_blob,
                        deepcopy(getattr(message, self.encrypted_blob)))
            for field in self.encrypted_fields:
                try:
                    logging.debug('%s writing field %s on msg#%s', "re"
                                  if rewrite else "", field, message.uuid)
                    try:
                        rewrite_key(field, getattr(message, self.decrypted_blob),
                                    self.decrypt, self.boxes, message.keyid_client)
                    except AttributeError:
                        rewrite_key(field, getattr(message, self.decrypted_blob),
                                    self.decrypt, self.boxes, None)

                except CryptoError as error:
                    raise RuntimeError("Error decrypting {field}: {str(ex)}") \
                            from error
