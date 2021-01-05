#!/bin/env python3

import threading
import requests
import psycopg2
import logging
import argparse
import configparser
import time
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
import random
import json


class Work(object):
    """Randomized Stock ieterator
    """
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
    def __init__(self, config=None):
        super().__init__(daemon=True)
        self.name = self.__class__.__name__
        self.config = config
        self._connection = None
        self._url = None
        self._path = None
        # Get encryption key
        keyfile = self.config['Write']['db_key_file']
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
        logging.debug('Starting')
        self.start()

    @property
    def dbconfig(self):
        return self.config['database']

    @property
    def api_admin_url(self):
        if self._path is None:
            self._path = self.config[self.name]['api_admin_url']
            if self._path[0] == '/':
                self._path = self._path[1:]
        return self._path

    @property
    def url(self):
        if self._url is None:
            self._url = '{}/{}'.format(
                self.config[self.name]['hosturl'], self.api_admin_url)
        return self._url

    @property
    def certs(self):
        return (self.config['Get']['cert'], self.config['Get']['key'])

    @property
    def connection(self):
        if self._connection is None:
            # Get relevant DB items from config
            self._connection = psycopg2.connect(**self.dbconfig)
        return self._connection

    def getStock(self, skip):
        logging.debug('Getting stock')
        with self.connection.cursor() as cursor:
            sql = ('select id, name, email '
                   'from administrators '
                   'where otp_url is null')
            cursor.execute(sql)
            stock = {}
            for item in Work(cursor.fetchall()):
                id, name, email = item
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
        return json.dumps(
            {'nonce': nonce, 'ctext': ctext, 'keyid': self.keyid})

    def write(self, id, **kwargs):
        keys = ['{}=%s'.format(k) for k in kwargs.keys()]
        for k, v in kwargs.items():
            if k in ['initial_password', 'otp_url']:
                kwargs[k] = self.encrypt(v)
        with self.connection.cursor() as cursor:
            sql = ('update administrators '
                   'set {}, updated_at = current_timestamp '
                   'where id = {}'.format(', '.join(keys), id))
            cursor.execute(sql, tuple(kwargs.values()))
            self.connection.commit()
        return

    def register(self, **kwargs):
        id = kwargs.pop('id')
        res = requests.post(self.url, cert=self.certs, data=kwargs)
        res.raise_for_status()
        self.write(id, **res.json())

    def run(self):
        interval = 1
        interval_max = int(self.config[self.name]['polling_interval_max'])
        skip = []
        while True:
            for id, item in self.getStock(skip).items():
                try:
                    logging.debug('Processing item#{}'.format(id))
                    self.register(**item)
                except Exception as ex:
                    logging.error(
                        'Error: While registering admin item#{}'.format(id))
                    logging.error(str(ex))
                    skip.append(id)
                interval = 1
            else:
                interval = min(interval*2, interval_max)
                time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(prog='Harrie5 Administrators')
    parser.add_argument('-c', '--config',
                        help='Configuration file',
                        default='harrie5.conf',
                        type=argparse.FileType('r'))
    args = parser.parse_args()
    config = configparser.ConfigParser()
    config.read_file(args.config)
    logging.basicConfig(
        level=getattr(logging, config['main']['loglevel']),
        format=config['main']['logformat'])
    t = AdminRegistration(config)
    t.join()


if __name__ == '__main__':
    main()
