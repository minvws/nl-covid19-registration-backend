#!/bin/env python3
import argparse
import configparser
import psycopg2
import nacl.public
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey

def encrypt(mybox, item):
    if isinstance(item, str):
        item = item.encode()
    return mybox.encrypt(item, encoder=Base64Encoder).decode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Decode')
    parser.add_argument('-c', '--config', help='Configuration file', default='harrie5.conf',
                        type=argparse.FileType('r'))

    args = parser.parse_args()
    config = configparser.ConfigParser()
    config.read_file(args.config)

    # Support old style config
    config_section = 'DecryptEC' if 'DecryptEC' in config else 'DEFAULT' # pylint: disable=invalid-name
    keyid, rawkey = RetrieveHSMKey().rawkey_from_file('ec_priv_key_file', section=config_section)
    private = nacl.public.PrivateKey(rawkey, encoder=Base64Encoder)
    key = private.public_key
    del private
    box = nacl.public.SealedBox(key)

    connection = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})

    sql_select = 'SELECT bsn, big FROM bsn_big'  # pylint: disable=invalid-name
    sql_insert = 'INSERT INTO bsn_big_encrypted (bsn, big, key_id) VALUES (%s, %s, %s)'  # pylint: disable=invalid-name

    try:
        with connection.cursor() as getCursor:
            getCursor.execute(sql_select)
            for source in getCursor.fetchall():
                bsn, big = source
                bsn = encrypt(box, str(bsn).encode())
                big = encrypt(box, str(big).encode())
                with connection.cursor() as insCursor:
                    insCursor.execute(sql_insert, (bsn, big, keyid))
    except Exception:   # pylint: disable=broad-except
        connection.rollback()
    else:
        connection.commit()
