#!/bin/env python3

import json
import argparse
from datetime import datetime
import re
import logging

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


class Row:
    table_columns = [
        "id",
        "external_id",
        "lot_number",
        "vaccine_name",
        "applicator",
        "agb_code",
        "selection_criterion",
        "year_of_birth",
        "postal_code_digits",
        "first_vaccination",
        "second_vaccination",
        "gender",
        "vaccination_location_postal_code_digits",
        "created_at",
        "updated_at",
        "city",
        "region",
        "type_of_identification",
        "payload",
        "exported_at",
        "recipient",
        "initiator",
    ]

    @classmethod
    def sql(cls, search, amount, is_exported=None):
        wheres = []
        items = list(search.keys())
        for index in range(len(items)):
            if isinstance(search[items[index]], tuple):
                wheres += [" {} ".format(items[index]) + "in(%s)"]
            else:
                wheres += [" {} ".format(items[index]) + ("is null" if search[items[index]] == 'null' else "= %s")]
            if search[items[index]] == 'null':
                del items[index]

        if is_exported is not None:
            wheres += [("NOT " if is_exported else "") + "EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id)"]

        return "SELECT {} FROM vaccinations v LEFT JOIN exported ON exported.vaccinations_id = v.id {}{} " \
               "ORDER BY id ASC LIMIT {};".format(", ".join(cls.table_columns), "WHERE" if wheres else "", " AND ".join(wheres), amount)

    def __init__(self, keyid: str, box: nacl.secret.SecretBox, bsn_service: BSNOpvragenService, row_data):
        self._bsn_service = bsn_service
        self._row = dict(zip(Row.table_columns, row_data))
        self._decrypted = self._decrypt(keyid, box)

    def _decrypt(self, keyid, box) -> dict:
        payload = self._row['payload']
        nonce = Base64Encoder.decode(payload['nonce'])
        if payload['keyid'] != keyid:
            raise ValueError('cannot decrypt; mismatching keyid')
        decrypted_json = box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        return json.loads(decrypted_json)

    def get_field(self, field):
        return self._row[field]

    def get_decrypted(self, field):
        return self._decrypted[field]

    def get_id(self):
        return self._row['id']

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

    def _get_batchnummer(self):
        batch_number = self._row['lot_number']
        return batch_number

    def _get_agb_code(self):
        agb_code = self._row['agb_code']
        # Remove all non-digit characters and add leading zeros
        return '{0!s:>08}'.format(re.sub(_RE_ONLY_NUMBERS, "", agb_code))

    def _get_selectie_criterium(self):
        return self._row['selection_criterion']

    def _get_jab_date(self):
        return datetime.strptime(self._decrypted['date_of_vaccination'], "%Y-%m-%d")

    def _check_bsn_online(self):
        from app.harrie5.plugins.bsn import validate as BSNValidate
        try:
            return BSNValidate(self._decrypted['bsn'], self._decrypted['surname'], self._decrypted['date_of_birth'])
        except Exception as e:
            return False, str(e)


class Query:
    def __init__(self, keyid, box, conn, bsn_service: BSNOpvragenService):
        self.keyid = keyid
        self.box = box
        self.conn = conn
        self.bsn_service = bsn_service

    def export(self, search, amount, is_exported):
        rows = []
        with self.conn.cursor() as cursor:
            sql = Row.sql(search, amount, is_exported)
            values = tuple(search.values())
            cursor.execute(sql, values)
            for row_data in cursor.fetchall():
                try:
                    rows.append(Row(self.keyid, self.box, self.bsn_service, row_data))
                except Exception as e:
                    logging.warning("could not process vaccination with id {}: {}".format(row_data[0], str(e)))
        self.conn.commit()
        return rows


def filter_decrypted(data, search):
    output = []
    for index in range(len(data)):
        entry = data[index]
        skip = False
        for field in search:
            if not entry.get_decrypted(field) == search[field]:
                skip = True
                break
        if not skip:
            output.append(entry)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='check')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    # Non-encrypted query parameters
    parser.add_argument('-m', '--maximum', help='Maximum amount of records', default=42, type=int, required=False)
    parser.add_argument('-X', '--private', help='Show private information', action='store_true')
    parser.add_argument('-x', '--checkbsn', help='Check BSN online', action='store_true')
    parser.add_argument('-E', '--exported', help='Only return exported records', action='store_true')
    parser.add_argument('-N', '--notexported', help='Only return non-exported records', action='store_true')
    parser.add_argument('-i', '--id', help='Database identifier', default=None, type=int, required=False)
    parser.add_argument('--idfromfile', help='Database identifier', default=None, type=str, required=False)
    parser.add_argument('-e', '--external', help='UUID', default=None, type=str, required=False)
    parser.add_argument('-l', '--lot', help='Lot number', default=None, type=str, required=False)
    parser.add_argument('-v', '--vaccinename', help='Vaccine name', default=None, type=str, required=False)
    parser.add_argument('-a', '--applicator', help='Applicator', default=None, type=str, required=False)
    parser.add_argument('-A', '--agb', help='Database identifier', default=None, type=str, required=False)
    parser.add_argument('-s', '--selection', help='Selection criterion', default=None, type=int, required=False)
    parser.add_argument('-y', '--year', help='Year of birth', default=None, type=str, required=False)
    parser.add_argument('-p', '--postal', help='Postal code digits', default=None, type=int, required=False)
    parser.add_argument('-1', '--first', help='First vaccination (YYYY-MM-DD)', default=None, type=str, required=False)  # DATE
    parser.add_argument('-2', '--second', help='Second vaccination (YYYY-MM-DD)', default=None, type=str, required=False)  # DATE
    parser.add_argument('-g', '--gender', help='Gender', default=None, type=str, required=False)
    parser.add_argument('-P', '--locationpostal', help='Postal code digits of vaccination location', default=None, type=int, required=False)
    parser.add_argument('-C', '--city', help='City', default=None, type=str, required=False)
    parser.add_argument('-r', '--region', help='Region', default=None, type=str, required=False)
    parser.add_argument('-I', '--identification', help='Type of identification', default=None, type=str, required=False)
    # Decrypted fields
    parser.add_argument('-b', '--bsn', help='BSN (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-z', '--zorgnummer', help='Zorgnummer (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-V', '--dateofvaccination', help='Date of vaccination (YYYY-MM-DD) (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-B', '--dateofbirth', help='Date of birth (YYYY-MM-DD) (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-n', '--note', help='Note (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-S', '--surname', help='Surname (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-L', '--location', help='Location (decrypted)', default=None, type=str, required=False)

    args = parser.parse_args()

    exported = None
    if args.exported:
        exported = True
    if args.notexported:
        exported = False

    private = False
    if args.private:
        private = True

    checkbsn = False
    if args.checkbsn:
        checkbsn = True

    search = {}

    if args.id:
        search["id"] = args.id
    if args.idfromfile:
        search["id"] = tuple([x.rstrip() for x in open(args.idfromfile, "r").readlines()])
    if args.external:
        search["external_id"] = args.external
    if args.lot:
        search["lot_number"] = args.lot
    if args.vaccinename:
        search["vaccine_name"] = args.vaccinename
    if args.applicator:
        search["applicator"] = args.applicator
    if args.agb:
        search["agb_code"] = args.agb
    if args.selection:
        search["selection_criterion"] = args.selection
    if args.year:
        search["year_of_birth"] = args.year
    if args.first:
        search["first_vaccination"] = args.first
    if args.second:
        search["second_vaccination"] = args.second
    if args.gender:
        search["gender"] = args.gender
    if args.postal:
        search["postal_code_digits"] = args.postal
    if args.locationpostal:
        search["vaccination_location_postal_code_digits"] = args.locationpostal
    if args.city:
        search["city"] = args.city
    if args.region:
        search["region"] = args.region
    if args.identification:
        search["type_of_identification"] = args.identification

    decrypted_search = {}

    if args.bsn:
        decrypted_search["bsn"] = args.bsn
    if args.zorgnummer:
        decrypted_search["zorgnummer"] = args.zorgnummer
    if args.dateofvaccination:
        decrypted_search["date_of_vaccination"] = args.dateofvaccination
    if args.dateofbirth:
        decrypted_search["date_of_birth"] = args.dateofbirth
    if args.note:
        decrypted_search["note"] = args.note
    if args.surname:
        decrypted_search["surname"] = args.surname
    if args.location:
        decrypted_search["location"] = args.location

    config.read_file(args.config)  # Load configuration file into the global configuration object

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

    exporter = Query(keyid, box, conn, bsn_service)
    data = exporter.export(search, args.maximum + 1, exported)
    sql = Row.sql(search, args.maximum, exported)

    too_many_results = (len(data) > args.maximum)
    if too_many_results:
        _ = data.pop()

    amount_unfiltered = len(data)
    data = filter_decrypted(data, decrypted_search)
    if checkbsn:
        for index in range(len(data)):
            data[index]._row['bsn_checked'] = data[index]._check_bsn_online()
    if private:
        for index in range(len(data)):
            data[index]._decrypted['bsn_date_of_birth'] = None
            data[index]._decrypted['bsn_surname'] = None
            bsn = bsn_service.request(data[index]._decrypted['bsn'])
            if bsn['Geboortedatum'] is not None and bsn['Geslachtsnaam'] is not None:
                data[index]._decrypted['bsn_date_of_birth'] = bsn['Geboortedatum'].Werkelijk
                data[index]._decrypted['bsn_surname'] = bsn['Geslachtsnaam'].Werkelijk

    amount = len(data)

    fields = [
        "id",
        "external_id",
        "lot_number",
        "vaccine_name",
        "applicator",
        "agb_code",
        "selection_criterion",
        "year_of_birth",
        "postal_code_digits",
        "first_vaccination",
        "second_vaccination",
        "gender",
        "vaccination_location_postal_code_digits",
        "created_at",
        "updated_at",
        "city",
        "region",
        "type_of_identification",
        "exported_at",
        "recipient",
        "initiator",
    ]

    if checkbsn:
        fields.append("bsn_checked")

    if private:
        decrypted_fields = [
            'bsn',
            'zorgnummer',
            'date_of_vaccination',
            'date_of_birth',
            'note',
            'surname',
            'location',
            'bsn_date_of_birth',
            'bsn_surname'
        ]
    else:
        decrypted_fields = [
            'date_of_vaccination',
            'note',
            'location',
        ]

    print()

    for index in range(len(data)):
        print("---- [ Result #{:<8} ] ------------------------------------------------------------------------------------------------------".format(index))
        for n in range(len(fields)):
            value = data[index].get_field(fields[n])
            if not value:
                value = "NULL"
            print("{:<40} | {}".format(fields[n], value))
        for n in range(len(decrypted_fields)):
            value = data[index].get_decrypted(decrypted_fields[n])
            if not value:
                value = "NULL"
            print("{:<40} | {}".format("* " + decrypted_fields[n], value))
        print()

    print()
    print("Total records read from the database: {}, records remaining after filter: {}".format(amount_unfiltered, amount))

    if too_many_results:
        print()
        print("<<<<<< Too many results, increase the limit ({}) or be more specific inn your query! >>>>>>".format(args.maximum))

    print()

    print("{}".format(sql))

    print()
