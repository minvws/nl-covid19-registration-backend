#!/bin/env python3

import json
import argparse
import csv
import io
from datetime import datetime, timezone, timedelta
from subprocess import PIPE, Popen
import re
import logging
import inspect

import psycopg2
import nacl.secret
import nacl.hash
from nacl.encoding import Base64Encoder
import app.harrie5.modules  # noqa: F401 Need to import modules because of circular dependencies
from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config


_RE_ONLY_NUMBERS = re.compile(r'\D+')
_FIRST_EVER = datetime(2021, 1, 6, 0, 0, 0, 0)
_DATABASE_DATE_FORMAT = "%Y-%m-%dT%H:%i:%s"
_EXPORT_DATE_FORMAT = "%d-%m-%Y"


class ChargeNumberService:
    def __init__(self):
        with open('resources/master-data/charge-numbers.csv', 'r') as f:
            self.charge_numbers = [row for row in csv.DictReader(f, delimiter=";")]
        self.by_batch_number = {row['batch_number']: row for row in self.charge_numbers}
        self.first_delivery = {
            row['batch_number']: datetime.strptime(row['first_delivery_date'], _EXPORT_DATE_FORMAT)
            for row in self.charge_numbers
        }

    def to_valid_batch_number(self, batch_number: str) -> str:
        if not batch_number:
            raise ValueError('cannot convert empty batch number to valid batch number')

        batch_number = batch_number.upper()
        batch_number = batch_number.replace(" ", "")

        valid_alternatives = []
        for r in self.charge_numbers:
            if r['batch_number'] == batch_number:
                return batch_number

            # catch cases where people have entered '6795' --> EJ6795
            # 6795... moderna 300046795 --> 300046795
            if r['batch_number'].find(batch_number) >= 0:
                valid_alternatives.append(r['batch_number'])

            # 'Pfizer-BioNTech EJ6795'  --> EJ6795
            elif batch_number.find(r['batch_number']) >= 0:
                valid_alternatives.append(r['batch_number'])

        if not valid_alternatives:
            raise ValueError('could not recuperate batch number ("{}")'.format(batch_number))

        if len(valid_alternatives) == 1:
            return valid_alternatives[0]

        logging.warning(f'found {len(valid_alternatives)} valid alternatives for batch number {batch_number}')
        return sorted(valid_alternatives, key=lambda b: len(b))[0]

    def get_first_delivery_date(self, batch_number: str) -> datetime:
        return self.first_delivery[batch_number]

    def get_charge_number(self, batch_number: str) -> str:
        return self.by_batch_number[batch_number]['charge_number']


class ExportRow:
    table_columns = ["id", "external_id", "lot_number", "agb_code", "payload", "year_of_birth", "selection_criterion"]
    csv_columns = ["bsn", "zorgnummer", "geboortedatum", "voornaam", "voorvoegsel", "geslachtsnaam", "postcode",
                   "huisnummer", "toevoeging", "datum_toediening", "vaccinnaam", "batchnummer", "agb_code",
                   "selectie_criterium"]

    @classmethod
    def sql(cls):
        return """
        SELECT %s
        FROM vaccinations v
        WHERE type_of_identification = 'bsn'
        AND NOT EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id)
        AND validated = TRUE;
        """ % ", ".join(cls.table_columns)

    def __init__(self, keyid: str, box: nacl.secret.SecretBox,
                 bsn_service: BSNOpvragenService, charge_number_service: ChargeNumberService,
                 row_data):
        self._bsn_service = bsn_service
        self._charge_number_service = charge_number_service

        self._row = dict(zip(ExportRow.table_columns, row_data))
        self._decrypted = self._decrypt(keyid, box)

    def _decrypt(self, keyid, box) -> dict:
        payload = self._row['payload']
        nonce = Base64Encoder.decode(payload['nonce'])
        if payload['keyid'] != keyid:
            raise ValueError('cannot decrypt; mismatching keyid')
        decrypted_json = box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        return json.loads(decrypted_json)

    def get_id(self):
        return self._row['id']

    def get_csv_column(self, col_name):
        try:
            method = getattr(self, f"_get_{col_name}")
            return method()
        except AttributeError:
            return ""

    def get_csv_row(self):
        return [self.get_csv_column(col_name) for col_name in self.csv_columns]

    def validate(self):
        for name, method in inspect.getmembers(self, predicate=inspect.ismethod):
            if name.startswith("_validate_"):
                method()

    def _get_bsn(self):
        return self._decrypted['bsn']

    def _get_geboortedatum(self):
        if 'date_of_birth_bsn' in self._decrypted:
            bdate = self._decrypted['date_of_birth_bsn']
        else:
            bsn = self._bsn_service.request(self._decrypted['bsn'])
            if bsn['Geboortedatum'] is None:
                raise ValueError('BSN response does not contain date of birth')
            bdate = bsn['Geboortedatum'].Werkelijk

        return f"{bdate[-2:]}-{bdate[4:6]}-{bdate[:4]}"

    def _get_geslachtsnaam(self):
        return self._decrypted['surname']

    def _get_datum_toediening(self):
        date = self._decrypted['date_of_vaccination']
        return f"{date[-2:]}-{date[5:7]}-{date[:4]}"

    def _get_vaccinnaam(self):
        batch_number = self._get_batchnummer()
        return self._charge_number_service.get_charge_number(batch_number)

    def _get_batchnummer(self):
        batch_number = self._charge_number_service.to_valid_batch_number(self._row['lot_number'])
        return batch_number

    def _get_agb_code(self):
        agb_code = self._row['agb_code']
        # Remove all non-digit characters and add leading zeros
        return '{0!s:>08}'.format(re.sub(_RE_ONLY_NUMBERS, "", agb_code))

    def _get_selectie_criterium(self):
        return self._row['selection_criterion']

    def _get_jab_date(self):
        return datetime.strptime(self._decrypted['date_of_vaccination'], "%Y-%m-%d")

    def _validate_jab_after_delivery(self):
        batch_number = self._get_batchnummer()
        assert self._charge_number_service.get_first_delivery_date(batch_number) <= self._get_jab_date()

    def _validate_after_first_ever(self):
        assert _FIRST_EVER <= self._get_jab_date()

    def _validate_before_tomorrow(self):
        assert self._get_jab_date() < datetime.now() + timedelta(days=1)


class Exporter:
    def __init__(self, keyid, box, conn,
                 bsn_service: BSNOpvragenService, charge_number_service: ChargeNumberService):
        self.keyid = keyid
        self.box = box
        self.conn = conn
        self.bsn_service = bsn_service
        self.charge_number_service = charge_number_service

    def export(self, exported_at):
        """
        Export all vaccinations that have not yet been exported

        Returns a tuple containing a string with the output data in CSV format and a list of identifiers of the
        exported records
        """
        csvfile = io.StringIO()
        csvwriter = csv.writer(csvfile, delimiter=';')
        exported_ids = []
        amount = 0
        with self.conn.cursor() as cursor:
            cursor.execute(ExportRow.sql())
            for row_data in cursor.fetchall():
                try:
                    row = ExportRow(self.keyid, self.box, self.bsn_service, self.charge_number_service,
                                    row_data)
                    row.validate()

                    csvwriter.writerow(row.get_csv_row())
                    exported_ids.append(row.get_id())
                    amount += 1
                except Exception as e:
                    logging.warning("could not export vaccination with id {}: {}".format(row_data[0], str(e)))

        csvfile.seek(0)
        output = "Header;CIMS-1.0;B0001;{};{}\n".format(exported_at.strftime("%Y%m%d%H%M"), amount)
        for line in csvfile:
            output += line.strip() + "\n"

        return output, exported_ids

    def mark(self, ids, exported_at, recipient, initiator):
        """
        Mark records as exported
        """
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(
                    "prepare insertexport as "
                    "INSERT INTO exported(vaccinations_id, exported_at, recipient, initiator) "
                    "VALUES ($1, $2, $3, $4);"
                )
                for id in ids:
                    cursor.execute(
                        "execute insertexport (%s, %s, %s, %s);", (id, exported_at, recipient, initiator)
                    )
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise Exception("Marking the exported records as exported failed!", e)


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
        raise Exception("OpenSSL returned an error", error)
    if p.returncode != 0:
        raise Exception("OpenSSL returned a non zero return code", p.returncode)
    encrypted_data = output[0].decode('utf-8')
    return encrypted_data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Create CSV export')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument('-e', '--encrypt', help='Encrypt the output', action='store_true')
    parser.add_argument('-E', '--certificate', help='Path to an encryption certificate', default=None, type=str, required=False)
    parser.add_argument('-i', '--initiator', help='Initiator of the export action', default='not specified', type=str)
    parser.add_argument('-r', '--recipient', help='Recipient of the exported data', default='not specified', type=str)
    parser.add_argument('-o', '--output', help='File to which the exported data should be written (default: BRBA-B0001-YYYYMMDDhhmm.csv[.smime])', default=None, type=str, required=False)
    args = parser.parse_args()
    config.read_file(args.config)  # Load configuration file into the global configuration object

    encryption_cert = None
    if args.encrypt:
        if args.certificate:
            encryption_cert = args.certificate
        else:
            encryption_cert = config['export']['certificate']
    elif args.certificate:
        print("Error: encryption certificate provided but encryption disabled, please use -E only in combination with -e")
        exit(1)

    # Load keys
    keyfile = config['DEFAULT']['encrypt_key_file']
    try:
        with open(keyfile, 'r') as infile:
            key = infile.read().strip()
    except IOError as e:
        raise Exception('Fatal: encrypt_key file could not be read. Aborting.', e)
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

    bsn_service = BSNOpvragenService()
    charge_number_service = ChargeNumberService()

    exporter = Exporter(keyid, box, conn, bsn_service, charge_number_service)
    exported_at = datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo)
    data, ids = exporter.export(exported_at)

    if encryption_cert:
        data = encrypt(data, encryption_cert)

    output_filename = args.output if args.output else "BRBA-B0001-{}.csv{}".format(exported_at.strftime("%Y%m%d%H%M"), ".smime" if encryption_cert else "")

    with open(output_filename, "w") as output_file:
        output_file.write(data)

    exporter.mark(ids, exported_at, args.initiator, args.recipient)

    print(output_filename)
