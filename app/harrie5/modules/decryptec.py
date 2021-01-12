
import nacl
import nacl.public
import logging
from nacl.encoding import Base64Encoder
from .thread import Thread


class DecryptEC(Thread):

    def __init__(self, inQueue, outQueue=None, config=None):
        super().__init__(inQueue, outQueue, config)
        keyfile = self.config['ec_priv_key_file']
        try:
            with open(keyfile, 'r') as infile:
                rawkey = infile.read().strip()
        except IOError as ex:
            raise Exception(
                'Fatal: ec_priv_key_file could not be read. Aborting.'
                ).with_traceback(ex.__traceback__)
        self.key = nacl.public.PrivateKey(rawkey, encoder=Base64Encoder)
        self.box = nacl.public.SealedBox(self.key)
        self.encrypted_fields = [
            v.strip()
            for v
            in self.config['encrypted_fields'].split(',')
        ]
        self.start()

    def process(self, message):
        """EC decrypt the EC encrypted fields in message
        """
        if message.is_ec_encrypted and not message.is_rsa_encrypted:
            result = {}
            for field in message.fields:
                try:
                    value = getattr(message, field)
                    if field in self.encrypted_fields:
                        if len(value) < 16:
                            # Size of encrypted value can never be shorter
                            # than HMAC. This field is unencrypted.
                            logging.warning(
                                'Field {} unencrypted, msg#{}'.format(
                                    field, message.uuid))
                            result[field] = value
                        else:
                            result[field] = self.box.decrypt(
                                value, encoder=Base64Encoder)
                    else:
                        result[field] = value
                except Exception as ex:
                    raise Exception(
                        "Error decrypting {}: {}".format(field, str(ex)))
            message.ec_decrypted = result
