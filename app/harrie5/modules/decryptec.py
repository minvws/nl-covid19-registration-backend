from typing import Union
from copy import deepcopy
import queue
import logging
import nacl
import nacl.public
from nacl.encoding import Base64Encoder
from app.harrie5.model import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.utils.magic import rewrite_key


class DecryptEC(HarrieThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        keyfile = cls.config['ec_priv_key_file']
        try:
            with open(keyfile, 'r') as infile:
                rawkey = infile.read().strip()
        except IOError as error:
            raise Exception('Fatal: ec_priv_key_file could not be read. Aborting.') from error
        self.key = nacl.public.PrivateKey(rawkey, encoder=Base64Encoder)
        self.box = nacl.public.SealedBox(self.key)
        self.encrypted_blob = cls.config.get('ec_encrypted_blob', fallback='rsa_decrypted')
        self.decrypted_blob = cls.config.get('ec_decrypted_blob', fallback='ec_decrypted')
        self.encrypted_fields = cls.get_fields('decrypt_fields')
        self.start()

    def decrypt(self, value):
        if len(value) < 16:
            # Size of encrypted value can never be shorter
            # than HMAC. This field is unencrypted.
            # TODO: Now missing fieldname and message-id, needs fix?
            logging.warning('Field unencrypted')
            return value
        value_decrypted = self.box.decrypt(value, encoder=Base64Encoder)
        return value_decrypted.decode() if isinstance(value_decrypted, bytes) else value_decrypted

    def process(self, message: Message):
        """EC decrypt the EC encrypted fields in message"""
        if message.is_ec_encrypted and not message.is_rsa_encrypted:
            rewrite = True
            if self.decrypted_blob != self.encrypted_blob:
                rewrite = False
                setattr(message, self.decrypted_blob, deepcopy(getattr(message, self.encrypted_blob)))
            for field in self.encrypted_fields:
                try:
                    logging.debug('%swriting field %s on msg#%s', "re" if rewrite else "", field, message.uuid)
                    rewrite_key(field, getattr(message, self.decrypted_blob), self.decrypt)
                except Exception as ex:
                    raise Exception(f"Error decrypting {field}: {str(ex)}") from ex
