#!/bin/env python3

import json
import argparse
import csv
import io
from datetime import datetime, timezone
from subprocess import PIPE, Popen

import psycopg2
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
import app.harrie5.modules  # noqa: F401 Need to import modules because of circular dependencies
from app.harrie5.plugins import plugins
from app.harrie5.config import config


class Exporter:
    def __init__(self, keyid, box, conn):
        self.keyid = keyid
        self.box = box
        self.conn = conn

    def export(self, exported_at=datetime.now()):
        """
        Export all vaccinations that have not yet been exported

        Returns a tuple containing a string with the output data in CSV format and a list of identifiers of the exported records
        """
        csvfile = io.StringIO()
        csvwriter = csv.writer(csvfile, delimiter=';')
        exported_ids = []
        amount = 0
        with self.conn.cursor() as cursor:
            sql = (
                "SELECT id, external_id, lot_number, agb_code, payload, year_of_birth, selection_criterion "
                "FROM vaccinations v "  # (the v is the reference used in the sub query)
                "WHERE type_of_identification = 'bsn' "
                "AND NOT EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id)"  # Filter already exported entries
            )
            cursor.execute(sql)
            for id, uuid, lot_number, agb_code, payload, year_of_birth, selection_criterion in cursor.fetchall():
                # payload = json.loads(payload)
                nonce = Base64Encoder.decode(payload['nonce'])
                if payload['keyid'] == self.keyid:
                    decrypted = json.loads(self.box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode())
                    date = decrypted['date_of_vaccination']
                    date = [date[-2:], date[5:7], date[:4]]
                    date = '-'.join(date)
                    bdate = None
                    if 'date_of_birth_bsn' in decrypted:
                        bdate = decrypted['date_of_birth_bsn']
                    else:
                        try:
                            bsn = plugins.transformers['bsn_transform'].transform(decrypted['bsn'], {'bsn': True})
                            if bsn['date_of_birth_bsn'] is None:
                                continue
                        except Exception:
                            continue
                        bdate = bsn['date_of_birth_bsn']
                    bdate = [bdate[-2:], bdate[4:6], bdate[:4]]
                    bdate = '-'.join(bdate)
                    try:
                        agb_code = '{0!s:>08}'.format(agb_code.replace('/', '').replace('-', ''))
                    except Exception:
                        continue
                    exported_ids.append(id)
                    # fmt: off
                    csvwriter.writerow(
                        [
                            decrypted['bsn'],      # BSN
                            '',                    # Zorgnummer
                            bdate,                 # Geboortedatum
                            '',                    # Voornaam / voornamen
                            '',                    # Voorvoegsel geslachtsnaam
                            decrypted['surname'],  # Geslachtsnaam
                            '',                    # Postcode
                            '',                    # Huisnummer
                            '',                    # Huisnummer toevoeging
                            date,                  # Datum toediening
                            2924528,               # Vaccinnaam
                            lot_number,            # Batchnummer
                            agb_code,              # AGB code verantwoordelijke praktijk
                            selection_criterion,   # Selectie criterium (1 = medisch, 2 = beroeps, 3 = leeftijd)
                        ]
                    )
                    # fmt: on
                    amount += 1

        csvfile.seek(0)
        output = "Header;CIMS-1.0;B0001;{};{}\n".format(exported_at.strftime("%Y%m%d%H%M"), amount)
        for line in csvfile:
            output += line.strip() + "\n"

        return output, exported_ids

    def mark(self, ids, exported_at, recipient, initiator):
        """
        Mark records as exported
        """
        result = False
        exported_at_utc = exported_at.replace(tzinfo=timezone.utc)
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(
                    "prepare insertexport as "
                    "INSERT INTO exported(vaccinations_id, exported_at, recipient, initiator) "
                    "VALUES ($1, $2, $3, $4);"
                )
                for id in ids:
                    cursor.execute(
                        "execute insertexport (%s, %s, %s, %s);", (id, exported_at_utc, recipient, initiator)
                    )
            self.conn.commit()
            result = True
        except Exception as e:
            self.conn.rollback()
            print("Marking the exported records as exported failed!", e)
        return result


def encrypt(data, certificate):
    p = Popen(
        ['openssl', 'cms', '-encrypt', '-aes-256-cbc', '-outform', 'pem', certificate],
        stdout=PIPE,
        stdin=PIPE,
        stderr=PIPE,
    )
    p.communicate(input=data.encode('utf-8'))
    p.stdin.close()  # End of input
    p.wait()  # Wait for process to end
    output = p.communicate()  # Read encrypted data from stdout of the openssl process
    error = output[1].decode('utf-8')
    if len(error) > 0:
        raise Exception("OpenSSL returned an error, something went wrong!", error)
    if p.returncode != 0:
        raise Exception("OpenSSL returned a non zero return code, something went wrong!")
    encrypted_data = output[0].decode('utf-8')
    return encrypted_data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Create CSV export')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument('-e', '--encrypt', help='Encrypt the output', default=None, type=str, required=False)
    parser.add_argument('-i', '--initiator', help='Initiator of the export action', default='not specified', type=str)
    parser.add_argument('-r', '--recipient', help='Recipient of the exported data', default='not specified', type=str)
    args = parser.parse_args()
    config.read_file(args.config)  # Load configuration file into the global configuration object

    # Load keys
    keyfile = config['DEFAULT']['encrypt_key_file']
    try:
        with open(keyfile, 'r') as infile:
            key = infile.read().strip()
    except IOError:
        raise Exception('Fatal: encrypt_key file could not be read. Aborting.')
    keyid = nacl.hash.blake2b(key.encode(), encoder=Base64Encoder).decode()
    box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)

    # fmt: off
    # Connect to the database
    conn = psycopg2.connect(**{
        k: v
        for k, v
        in config['database'].items()
        if k not in config.defaults()
    })
    # fmt: on

    exporter = Exporter(keyid, box, conn)
    exported_at = datetime.now()
    (data, ids) = exporter.export(exported_at)
    if args.encrypt:
        data = encrypt(data, args.encrypt)
    if exporter.mark(
        ids, exported_at, args.initiator, args.recipient
    ):  # After the records have been marked as exported...
        print(data)  # ... print the exported data
