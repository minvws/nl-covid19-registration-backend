from unittest import TestCase

import logging
import psycopg2
import nacl.public
import nacl.hash
from nacl.encoding import Base64Encoder
from typing import Any, Dict, List, Union

from app.harrie5.config import config

memoryTable = None


def encrypt(box: nacl.public.SealedBox, item: str) -> str:
    """Encrypt an item using bix
    :returns: Encrypted string"""
    if isinstance(item, str):
        item = item.encode()
    return box.encrypt(item, encoder=Base64Encoder).decode()


def decrypt(box: nacl.public.SealedBox, item: str) -> Union[str, Any]:
    """Decrypt an item using box
    :returns: Decrypted str or object"""
    retObject = box.decrypt(item, encoder=Base64Encoder)
    if isinstance(retObject, bytes):
        retObject = retObject.decode()
    return retObject


def transformArgs() -> List[str]:
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['bsn']


def load_all():
    global memoryTable
    # Get the private key and derive the public key from it.
    with open(config['DEFAULT']['ec_priv_key_file'], mode='r') as keyfile:
        private = nacl.public.PrivateKey(keyfile.read().strip(), encoder=Base64Encoder)
        # public = private.public_key
    # Create a encrypting SealedBox and keyid from public key
    # keyid = nacl.hash.blake2b(public.encode(), encoder=Base64Encoder).decode()
    # Create a decrypting SealedBox from private key
    decbox = nacl.public.SealedBox(private)

    memoryTable = {}
    _conn = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})
    with _conn.cursor() as getCursor:
        # TODO: key rollover support.
        getCursor.execute('SELECT bsn, big FROM bsn_big_encrypted')
        for row in getCursor.fetchall():
            bsn, big = row
            memoryTable[decrypt(decbox, bsn)] = decrypt(decbox, big)


def transform(bsn: str) -> Dict[str, str]:
    if memoryTable is None:
        logging.debug('BSN BIG query, get connection')
        load_all()
    big = memoryTable.get(bsn, None)
    if big is None:
        logging.debug('Could not find BIG number')
    return {'big_nummer': big if not big is None else ''}

class GetBigNumberTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        with open('harrie5.conf', 'r') as conf:
            config.read_file(conf)

        self.bsn_big_table = {
            '1234567890': '89914839301',
            '9876543210': '89914839301',
        }

        global memoryTable
        memoryTable = self.bsn_big_table
    
    def test_validate_too_short(self):
        bsn_too_short = '4353'
        r = transform(bsn_too_short)
        self.assertEqual(r['big_nummer'], '')

    def test_validate_non_numerics(self):
        bsn_non_numerics = '435A'
        r = transform(bsn_non_numerics)
        self.assertEqual(r['big_nummer'], '')

    def test_validate_non_existing(self):
        bsn_non_existing = '567894321'
        r = transform(bsn_non_existing)
        self.assertEqual(r['big_nummer'], '')

    def test_bsn_to_big_number_transform(self):
        fake_bsn = list(self.bsn_big_table.keys())[0]
        actual_big = self.bsn_big_table[fake_bsn]

        r = transform(fake_bsn)
        self.assertEqual(r['big_nummer'], actual_big)

    def runTest(self):
        """Required, makes that every test is run"""