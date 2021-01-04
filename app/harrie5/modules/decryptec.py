
import nacl
import nacl.public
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
                    if field in self.encrypted_fields:
                        result[field] = self.box.decrypt(
                            getattr(message, field), encoder=Base64Encoder)
                    else:
                        result[field] = getattr(message, field)
                except Exception as ex:
                    raise Exception(
                        "Error decrypting {}: {}".format(field, str(ex))
                        ).with_traceback(ex.__traceback__)
            message.ec_decrypted = result
