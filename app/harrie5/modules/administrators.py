#!/bin/env python3

import threading
import logging
import time
import random
import json
from requests import RequestException
import psycopg2
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder

from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession
from app.harrie5.services.retrievehsmkey import RetrieveHSMKey
from app.harrie5.modules.thread import SleeperThread


class Work:
    """Randomized Stock iterator"""

    def __init__(self, stock):
        self.stock = list(set(stock))
        random.shuffle(self.stock)

    def __iter__(self):
        return self

    def __next__(self):
        return self.next()  # pylint: disable=E1102

    def next(self):
        if len(self.stock) > 0:
            return self.stock.pop()
        raise StopIteration()


class AdminRegistration(SleeperThread):
    def __init__(self):
        super().__init__()
        self.name = self.__class__.__name__
        self._connection = None
        self.api_post_admin_url = config[self.name]['api_post_admin_url']
        self._session = HarrieSession()
        # Get encryption key
        self.keyid, self.key = RetrieveHSMKey.get_instance().retrieve_rawkey(filename='encrypt_key_file')
        self.box = nacl.secret.SecretBox(self.key.encode(), encoder=Base64Encoder)
        self.stop_event = threading.Event()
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

    def get_stock(self, skip):
        logging.debug('Getting stock')
        try:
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
                for identifier, name, email in Work(cursor.fetchall()):
                    if identifier in skip:
                        continue
                    logging.debug('Adding item#%s', identifier)
                    stock[identifier] = {'id': identifier, 'name': name, 'email': email}
            self.connection.commit()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: while getting stock') from error
        return stock

    def encrypt(self, item):
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        ctext = self.box.encrypt(item.encode(), nonce, encoder=Base64Encoder)
        nonce = ctext.nonce.decode()
        ctext = ctext.ciphertext.decode()
        return json.dumps({'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid})

    def write(self, identifier, **kwargs):
        keys = ['{}=%s'.format(k) for k in kwargs]
        for key, value in kwargs.items():  # pylint: disable=C0201
            if key in ['initial_password', 'otp_url']:
                kwargs[key] = self.encrypt(value)
        try:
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
                sql = statement.format(', '.join(keys), identifier)  # nosec See #52.
                cursor.execute(sql, tuple(kwargs.values()))
            self.connection.commit()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: while writing') from error

    def register(self, **kwargs):
        identifier = kwargs.pop('id')
        try:
            res = self._session.post(self.api_post_admin_url, json=kwargs)
            self.write(identifier, **res)
        except RequestException as ex:
            raise Exception('Error: Status {} could not process admin: {}.'.
                            format(ex.response.status_code,ex.response.json())) from ex

    def run(self):
        interval = 1
        interval_max = int(config[self.name]['polling_interval_max'])
        skip = []
        while not self.stop_event.is_set():
            for identifier, item in self.get_stock(skip).items():
                try:
                    logging.debug('Processing item#%s', identifier)
                    self.register(**item)
                except Exception as ex:  # pylint: disable=W0703
                    logging.error('Error: While registering admin item#%s', identifier)
                    logging.error(str(ex))
                    skip.append(identifier)
                interval = 1
            interval = min(interval * 2, interval_max)
            self.sleep(interval)

    def check_timeout(self, timeout):
        self.join(timeout=timeout)
        if self.is_alive():
            return

        logging.debug('Thread %s stopped', self.name)
        raise TimeoutError

    def stop(self):
        logging.debug('Stopping thread %s cleanly', self.name)
        self.stop_event.set()
