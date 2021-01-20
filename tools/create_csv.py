#!/bin/env python3

import json
import argparse
import configparser
import csv
import io

import psycopg2
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
import app.harrie5.modules  # noqa: F401 Need to import modules because of circular dependencies
from app.harrie5.plugins import transformers


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Decode')
    parser.add_argument('-c', '--config',
                        help='Configuration file',
                        default='harrie5.conf',
                        type=argparse.FileType('r'))
    args = parser.parse_args()
    config = configparser.ConfigParser()
    config.read_file(args.config)

    keyfile = config['Write']['db_key_file']
    try:
        with open(keyfile, 'r') as infile:
            key = infile.read().strip()
    except IOError:
        raise Exception('Fatal: encrypt_key file could not be read. Aborting.')
    keyid = nacl.hash.blake2b(key.encode(), encoder=Base64Encoder).decode()
    box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)
    # Static hash key for more entropy
    hashkey = config['Write']['static_hash_key'].encode()

    # Get all vaccinations
    conn = psycopg2.connect(**config['database'])
    csvfile = io.StringIO()
    csvwriter = csv.writer(csvfile, delimiter=';')
    skip = ['some number']
    idsdone = open('ids_done.txt', 'a')
    with conn.cursor() as cursor:
        sql = (
            "SELECT external_id, lot_number, agb_code, payload, year_of_birth "
            "FROM vaccinations "
            "WHERE type_of_identification = 'bsn'"
        )
        cursor.execute(sql)
        for id, lot_number, agb_code, payload, year_of_birth in cursor.fetchall():
            # payload = json.loads(payload)
            nonce = Base64Encoder.decode(payload['nonce'])
            if payload['keyid'] == keyid:
                decrypted = json.loads(box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode())
                try:
                    bsn = transformers['bsn_transform'].transform(decrypted['bsn'], {'bsn': True})
                    if bsn['date_of_birth_bsn'] is None:
                        continue
                except Exception:
                    continue
                date = decrypted['date_of_vaccination']
                date = [date[-2:], date[5:7], date[:4]]
                date = '-'.join(date)
                bdate = bsn['date_of_birth_bsn']
                bdate = [bdate[-2:], bdate[4:6], bdate[:4]]
                bdate = '-'.join(bdate)
                try:
                    agb_code = '{0!s:>08}'.format(agb_code.replace('/', '').replace('-', ''))
                except Exception:
                    continue
                print(id, file=idsdone)
                mylist = [
                    decrypted['bsn'], '', bdate, '', '', decrypted['surname'], '', '', '',
                    date, 2924528, lot_number, agb_code, 2
                ]

                csvwriter.writerow(mylist)
    csvfile.seek(0)
    print('Header;CIMS-1.0;B0001;202101151350;50')
    for line in csvfile:
        print(line.strip())

    # get vaccine_name and agb_code
    # decrypt bsn from payload
    # write to csv
