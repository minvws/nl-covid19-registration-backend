import logging
import psycopg2
import nacl.public
import nacl.hash
from nacl.encoding import Base64Encoder
from typing import Any, Dict, List, Union

from app.harrie5.config import config

# Get the private key and derive the public key from it.
with open(config['DEFAULT']['ec_priv_key_file'], mode='r') as keyfile:
    private = nacl.public.PrivateKey(keyfile.read().strip(), encoder=Base64Encoder)
    public = private.public_key

# Create a encrypting SealedBox and keyid from public key
keyid = nacl.hash.blake2b(public.encode(), encoder=Base64Encoder).decode()
encbox = nacl.public.SealedBox(public)

# Create a decrypting SealedBox from private key
decbox = nacl.public.SealedBox(private)

_conn = None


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


def transform(bsn: str) -> Dict[str, str]:
    global _conn
    if _conn is None:
        logging.debug('BSN BIG query, get connection')
        _conn = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})

    enc_bsn = encrypt(encbox, bsn)
    big = None
    # TODO: What are we gonna do when keys are rotated?
    sql_select = 'SELECT big FROM bsn_big_encrypted WHERE keyid=%s AND bsn=%s'

    with _conn.cursor() as getCursor:
        getCursor.execute(sql_select, (enc_bsn))
        (big,) = getCursor.fetchone()
    big = decrypt(decbox, big)
    if big is None:
        logging.debug('Could not find BIG number')
    return {'big_nummer': big}
