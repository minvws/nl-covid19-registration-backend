

import logging
import psycopg2
import json
import nacl.secret
import nacl.utils
import nacl.hash
from datetime import datetime
from nacl.encoding import Base64Encoder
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
        self.hashkey = self.config['static_hash_key'].encode()
        # Get fields that should be stored in plain text
        self.plain_fields = [
            v.strip()
            for v
            in self.config['plain_fields'].split(',')
            if v != ''
        ]
        # Get fields that should be stored encrypted
        self.encrypted_fields = [
            v.strip()
            for v
            in self.config['encrypted_fields'].split(',')
            if v != ''
        ]
        self.start()

    def process(self, message):
        values = {}
        logging.debug('msg#{} Get plain fields'.format(message.uuid))
        for field in self.plain_fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value
        logging.debug('msg#{} Encrypt privacy fields'.format(message.uuid))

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
        digest = nacl.hash.blake2b(payload, key=self.hashkey)
        values['digest'] = digest.decode()
        # Encrypt payload
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        # Create encrypted data, contains both cipher and nonce
        enc_data = self.box.encrypt(payload, nonce, encoder=Base64Encoder)
        nonce = enc_data.nonce.decode()
        ctext = enc_data.ciphertext.decode()
        # Create the encrypted payload
        values['payload'] = json.dumps(
            {'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid})
        # Set created_at to now
        values['created_at'] = datetime.now()
        values['orig_message'] = json.dumps(message.payload)

        logging.debug('msg#{} Write to DB'.format(message.uuid))
        with self.connection.cursor() as cursor:
            # create a comma seperated list of fieldnames
            fieldnames = ', '.join(values)
            # create a values placeholder with a bunsh of '%s' strings
            fieldvalues = ', '.join(['%s'] * len(values))
            # format the SQL statement
            sql = 'insert into {} ({}) values ({});'
            sql = sql.format('vaccinations', fieldnames, fieldvalues)
            try:
                cursor.execute(sql, tuple(values.values()))
                # Make sure we have a metric for self too
                message._metrics[self.name].stop()
                # insert the metrics
                metricSql = (
                    'insert into processing_metrics '
                    '(source, runtime, created_at) '
                    'values (%s, %s, %s);')
                # insert all of them
                for k, v in message.metrics.items():
                    cursor.execute(metricSql, tuple(v.values()))
            except psycopg2.IntegrityError:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed')
            except Exception:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db')
            else:
                # commit the inserts
                self.connection.commit()
