import logging
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
import json


from .thread import DBThread


class Write(DBThread):

    def __init__(self, inQueue, outQueue=None, config=None):
        super().__init__(inQueue, outQueue, config)
        # Get encryption key
        keyfile = self.config['db_key_file']
        try:
            with open(keyfile, 'r') as infile:
                self.key = infile.read().strip()
        except IOError:
            raise Exception(
                'Fatal: db_key file could not be read. Aborting.')
        self.keyid = nacl.hash.blake2b(
            self.key.encode(), encoder=Base64Encoder).decode()
        self.box = nacl.secret.SecretBox(
            self.key.encode(), encoder=Base64Encoder)
        # Static hash key for more entropy
        self.hashkey = self.config['static_hash_key']
        # Get fields that should be stored in plain text
        self.plain_fields = [
            v.strip()
            for v
            in self.config['plain_fields'].split(',')
        ]
        # Get fields that should be stored encrypted
        self.encrypted_fields = [
            v.strip()
            for v
            in self.config['encrypted_fields'].split(',')
        ]
        self.start()

    def process(self, message):
        values = {}
        logging.debug('msg#{} Get plain fields'.format(message.id))
        for field in self.plain_fields:
            values[field] = getattr(message, field, '')
        logging.debug('msg#{} Encrypt privacy fields'.format(message.id))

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
        values['digest'] = nacl.hash.blake2b(
            payload, key=self.hashkey, encoder=Base64Encoder).decode()
        # Encrypt payload
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        ctext = self.box.encrypt(payload, nonce, encoder=Base64Encoder)
        nonce = ctext.nonce.encode()
        ctext = ctext.cipher.encode(nonce)
        values['payload'] = json.dumps({
            'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid})

        logging.debug('msg#{} Write to DB'.format(message.id))
        with self.connection.cursor() as cursor:
            # create a comma seperated list of fieldnames
            fieldnames = ', '.join(values)
            # create a values placeholder with a bunsh of '%s' strings
            fieldvalues = ', '.join(['%s'] * len(values))
            sql = 'insert into vaccinations ({}) values ({});'
            cursor.execute(
                sql.format(fieldnames, fieldvalues),
                tuple(values.values()))
            self.connection.commit()
