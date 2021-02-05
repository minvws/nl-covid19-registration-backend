#!/bin/env python3

import threading
import psycopg2
import logging
import time
import random
import json
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder

from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession


class Work(object):
    """Randomized Stock iterator"""

    def __init__(self, stock):
        self.stock = list(set(stock))
        random.shuffle(self.stock)

    def __iter__(self):
        return self

    def __next__(self):
        return self.next()

    def next(self):
        if len(self.stock) > 0:
            return self.stock.pop()
        raise StopIteration()


class AdminRegistration(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.name = self.__class__.__name__
        self._connection = None
        self.api_post_admin_url = config[self.name]['api_post_admin_url']
        self._session = HarrieSession()
        # Get encryption key
        keyfile = config[self.name]['encrypt_key_file']
        try:
            with open(keyfile, 'r') as infile:
                self.key = infile.read().strip()
        except IOError:
            raise Exception('Fatal: db_key file could not be read. Aborting.')
        self.keyid = nacl.hash.blake2b(self.key.encode(), encoder=Base64Encoder).decode()
        self.box = nacl.secret.SecretBox(self.key.encode(), encoder=Base64Encoder)
        logging.debug('Starting')
        self.start()

    @property
    def dbconfig(self):
        return config['database']

    @property
    def connection(self):
        if self._connection is None:
            # Get relevant DB items from config
            self._connection = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})
        return self._connection

    def getStock(self, skip):
        logging.debug('Getting stock')
        with self.connection.cursor() as cursor:
            # fmt: off
            sql = (
                'select id, name, email '
                'from administrators '
                'where otp_url is null'
            )
            # fmt: on
            cursor.execute(sql)
            stock = {}
            for id, name, email in Work(cursor.fetchall()):
                if id in skip:
                    continue
                logging.debug('Adding item#{}'.format(id))
                stock[id] = {'id': id, 'name': name, 'email': email}
            self.connection.commit()
        return stock

    def encrypt(self, item):
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        ctext = self.box.encrypt(item.encode(), nonce, encoder=Base64Encoder)
        nonce = ctext.nonce.decode()
        ctext = ctext.ciphertext.decode()
        return json.dumps({'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid})

    def write(self, id, **kwargs):
        keys = ['{}=%s'.format(k) for k in kwargs.keys()]
        for k, v in kwargs.items():
            if k in ['initial_password', 'otp_url']:
                kwargs[k] = self.encrypt(v)
        with self.connection.cursor() as cursor:
            # fmt: off
            statement = (
                'update administrators '
                'set {}, updated_at = current_timestamp '
                'where id = {}'
            )
            # fmt: on
            # All fieldnames used are either hardcoded in python or in the config file,
            # none are set by user input.
            sql = statement.format(', '.join(keys), id)  # nosec See #52.
            cursor.execute(sql, tuple(kwargs.values()))
            self.connection.commit()
        return

    def register(self, **kwargs):
        id = kwargs.pop('id')
        try:
            res = self._session.post(self.api_post_admin_url, json=kwargs)
            logging.debug("post res: {}".format(res))
            self.write(id, **res)
        except Exception as ex:
            raise Exception('Error: Status {} could not process admin: {}.'.format(ex.response.status_code,ex.response.json()))

    def run(self):
        interval = 1
        interval_max = int(config[self.name]['polling_interval_max'])
        skip = []
        while True:
            for id, item in self.getStock(skip).items():
                try:
                    logging.debug('Processing item#{}'.format(id))
                    self.register(**item)
                except Exception as ex:
                    logging.error('Error: While registering admin item#{}'.format(id))
                    logging.error(str(ex))
                    skip.append(id)
                interval = 1
            else:
                interval = min(interval * 2, interval_max)
                time.sleep(interval)

    def check_timeout(self, timeout):
        self.join(timeout=timeout)
        if self.is_alive():
            return

        logging.debug('Thread {} stopped'.format(self.name))
        raise TimeoutError
