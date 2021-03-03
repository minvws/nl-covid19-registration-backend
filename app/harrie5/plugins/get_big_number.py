from unittest import TestCase
from typing import Any, Dict, List, Union
import logging
import psycopg2
import nacl.public
import nacl.hash
from nacl.encoding import Base64Encoder
from app.harrie5.config import config
from app.harrie5.services.retrievehsmkey import RetrieveHSMKey

MEMORYTABLE = None


def encrypt(box: nacl.public.SealedBox, item: str) -> str:
    """Encrypt an item using bix
    :returns: Encrypted string"""
    if isinstance(item, str):
        item = item.encode()
    return box.encrypt(item, encoder=Base64Encoder).decode()


def decrypt(box: nacl.public.SealedBox, item: str) -> Union[str, Any]:
    """Decrypt an item using box
    :returns: Decrypted str or object"""
    ret_object = box.decrypt(item, encoder=Base64Encoder)
    if isinstance(ret_object, bytes):
        ret_object = ret_object.decode()
    return ret_object


def transformargs() -> List[str]:
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['bsn']


def load_all():
    global MEMORYTABLE
    # Get the private key and derive the public key from it.
    # with open(config['DEFAULT']['ec_priv_key_file'], mode='r') as keyfile:
    #     private = nacl.public.PrivateKey(keyfile.read().strip(), encoder=Base64Encoder)
    #     public = private.public_key
    keyid, privatekey = RetrieveHSMKey.get_instance().retrieve_rawkey(filename='ec_priv_key_file')
    private = nacl.public.PrivateKey(privatekey, encoder=Base64Encoder)
    # Create a encrypting SealedBox and keyid from public key
    # keyid = nacl.hash.blake2b(public.encode(), encoder=Base64Encoder).decode()
    # Create a decrypting SealedBox from private key
    decbox = nacl.public.SealedBox(private)

    MEMORYTABLE = {}
    _conn = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})
    with _conn.cursor() as get_cursor:
        # TODO: key rollover support.
        get_cursor.execute('SELECT bsn, big FROM bsn_big_encrypted')
        for row in get_cursor.fetchall():
            bsn, big = row
            MEMORYTABLE[decrypt(decbox, bsn)] = decrypt(decbox, big)


def transform(bsn: str) -> Dict[str, str]:
    if MEMORYTABLE is None:
        logging.debug('BSN BIG query, get connection')
        load_all()
    big = MEMORYTABLE.get(bsn, None)
    if big is None:
        logging.debug('Could not find BIG number')
    return {'big_nummer': big if big is not None else ''}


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

        global MEMORYTABLE
        MEMORYTABLE = self.bsn_big_table

    def test_validate_too_short(self):
        bsn_too_short = '4353'
        res = transform(bsn_too_short)
        self.assertEqual(res['big_nummer'], '')

    def test_validate_non_numerics(self):
        bsn_non_numerics = '435A'
        res = transform(bsn_non_numerics)
        self.assertEqual(res['big_nummer'], '')

    def test_validate_non_existing(self):
        bsn_non_existing = '567894321'
        res = transform(bsn_non_existing)
        self.assertEqual(res['big_nummer'], '')

    def test_bsn_to_big_number_transform(self):
        fake_bsn = list(self.bsn_big_table.keys())[0]
        actual_big = self.bsn_big_table[fake_bsn]

        res = transform(fake_bsn)
        self.assertEqual(res['big_nummer'], actual_big)

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
