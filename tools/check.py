#!/bin/env python3

import copy
import json
import argparse
import logging
from logging.handlers import SysLogHandler  # noqa: F401
from logging import Formatter
import psycopg2
import nacl.secret
import nacl.hash
from nacl.encoding import Base64Encoder

import app.harrie5.modules  # noqa: F401 Need to import modules because of circular dependencies
from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config

_DATABASE_DATE_FORMAT = "%Y-%m-%dT%H:%i:%s"
_EXPORT_DATE_FORMAT = "%d-%m-%Y"

logging.basicConfig(format='%(levelname)s:%(message)s')
# Some modules tend to spew lots of (possibly private) data
# We'll set the loglevel to CRITICAL for those.
logging.getLogger("zeep").setLevel(logging.CRITICAL)
logging.getLogger("urllib3").setLevel(logging.CRITICAL)
logging.getLogger("requests").setLevel(logging.CRITICAL)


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
        "version",
        "validated",
    ]

    @classmethod
    def sql(cls, search, amount, is_exported=None):
        wheres = []
        for item in copy.copy(search):
            if isinstance(search[item], tuple):
                wheres += ["{} ".format(item) + "in %s"]
            else:
                wheres += ["{} ".format(item) + ("is null" if search[item] == 'null' else "= %s")]
            if search[item] == 'null':
                del search[item]

        if is_exported is not None:
            wheres += [("NOT " if is_exported else " ") +\
                        "EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id)"]

        wheres += ["version is not null"]

        return ("SELECT {} FROM vaccinations v LEFT JOIN exported ON exported.vaccinations_id = v.id {}{} " \
                "ORDER BY id ASC LIMIT {};".format(", ".join(cls.table_columns),
                                                   "WHERE " if wheres else "", " AND ".join(wheres), amount),
                search)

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

    def _check_bsn_online(self):
        from app.harrie5.plugins.bsn import validate as BSNValidate
        try:
            return BSNValidate(self._decrypted['bsn'], self._decrypted['surname'], self._decrypted['date_of_birth'], self._row["type_of_identification"])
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
            (sql, search) = Row.sql(search, amount, is_exported)
            values = tuple(search.values())
            cursor.execute(sql, values)
            for row_data in cursor.fetchall():
                try:
                    rows.append(Row(self.keyid, self.box, self.bsn_service, row_data))
                except Exception as e:
                    logging.warning("could not process vaccination with id {}: {}".format(row_data[0], str(e)))
        self.conn.commit()
        return rows

    def updaterecord(self, field, primaryid, validated):
        with self.conn.cursor() as cursor:
            sql="UPDATE vaccinations set {} = %s where id = %s".format(field)
            cursor.execute(sql, (validated, primaryid))
        self.conn.commit()



def filter_decrypted(data, search):
    output = []
    for entry in data:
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
    parser.add_argument('-X', '--private', help='Use private information', action='store_true')
    parser.add_argument('-XXX', '--showprivate', help='Show private information', action='store_true')
    parser.add_argument('-x', '--checkbsn', help='Check BSN online', action='store_true')
    parser.add_argument('-u', '--uncheckedrecords', help='only unchecked records', default=None, type=str, required=False)
    parser.add_argument('-U', '--updatevalided', help='Update validated (needs -x explicitly set)', action='store_true')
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
    parser.add_argument('-R', '--registrant', help='Email of the registrant', default=None, type=str, required=False)
    # Decrypted fields
    parser.add_argument('-b', '--bsn', help='BSN (decrypted) will be read from input', action='store_true')
    parser.add_argument('-z', '--zorgnummer', help='Zorgnummer (decrypted)', action='store_true')
    parser.add_argument('-V', '--dateofvaccination', help='Date of vaccination (YYYY-MM-DD) (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-B', '--dateofbirth', help='Date of birth (YYYY-MM-DD) (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-n', '--note', help='Note (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-S', '--surname', help='Surname (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-L', '--location', help='Location (decrypted)', default=None, type=str, required=False)

    args = parser.parse_args()

    exported = True if args.exported else (False if args.notexported else None)
    showprivate = bool(args.showprivate)
    private = bool(args.private) or showprivate

    checkbsn = bool(args.checkbsn)
    updatevalided = bool(args.updatevalided)

    search = {}
    decrypted_search = {}

    searchlist = {"id": "id",
                  "external_id": "external",
                  "lot_number": "lot",
                  "vaccine_name": "vaccinename",
                  "applicator": "applicator",
                  "agb_code": "agb",
                  "selection_criterion": "selection",
                  "year_of_birth": "year",
                  "first_vaccination": "first",
                  "second_vaccination": "second",
                  "gender": "gender",
                  "postal_code_digits": "postal",
                  "vaccination_location_postal_code_digits": "locationpostal",
                  "city": "city",
                  "region": "region",
                  "type_of_identification": "identification",
                  "validated": "uncheckedrecords",
                  }
    decsearchlist = {"date_of_vaccination": "dateofvaccination",
                     "date_of_birth": "dateofbirth",
                     "note": "note",
                     "surname": "surname",
                     "location": "location",
                     "registrant": "registrant",
                     }

    # First the specials
    if args.idfromfile:
        search["id"] = tuple([x.rstrip() for x in open(args.idfromfile, "r").readlines()])
    if args.bsn:
        decrypted_search["bsn"] = input('Please enter BSN: ')
    if args.zorgnummer:
        decrypted_search["zorgnummer"] = input('Please enter zorgnummer: ')

    # Now the normals
    for key in searchlist:
        value = getattr(args, searchlist[key], None)
        if value:
            search[key] = value
    for key in decsearchlist:
        value = getattr(args, decsearchlist[key], None)
        if value:
            decrypted_search[key] = value

    config.read_file(args.config)  # Load configuration file into the global configuration object
    # Setup logging
    logger = logging.getLogger()  # Get the 'root' logger
    logger.setLevel(getattr(logging, config['main']['loglevel'].upper()))
    logHandler = SysLogHandler(facility=SysLogHandler.LOG_DAEMON, address=config['main']['loglocation'])
    logger.addHandler(logHandler)

    logHandler.setFormatter(Formatter(fmt=config['main']['logformat']))
    logging.warning("Tools/check started in %s mode with search %s and private_search %s",
                    "private" if private else "unprivileged",
                    str(search),
                    str(decrypted_search.keys()))

    if showprivate:
        logging.warning("Tools/check showing private data.")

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

    if private:
        for index, value in enumerate(data):
            data[index]._decrypted['bsn_date_of_birth'] = None
            data[index]._decrypted['bsn_surname'] = None

    if checkbsn:
        for index, value in enumerate(data):
            data[index]._row['bsn_checked'] = data[index]._check_bsn_online()
            if updatevalided:
                if isinstance(data[index]._row['bsn_checked'], bool) and data[index]._row['bsn_checked']:
                    exporter.updaterecord('validated', data[index]._row['id'], True)
                else:
                    exporter.updaterecord('validated', data[index]._row['id'], False)

    if updatevalided or showprivate:
        try:
            bsn = bsn_service.request(data[index]._decrypted['bsn'])
            if bsn['Geboortedatum'] is not None and bsn['Geslachtsnaam'] is not None:
                data[index]._decrypted['bsn_date_of_birth'] = bsn['Geboortedatum'].Werkelijk
                data[index]._decrypted['bsn_surname'] = bsn['Geslachtsnaam'].Werkelijk
            if updatevalided:
                if bsn['Woonplaatsnaam'] and data[index]._row['city'] is not bsn['Woonplaatsnaam'].Werkelijk:
                    exporter.updaterecord('city', data[index]._row['id'], bsn['Woonplaatsnaam'].Werkelijk)
                if bsn['GemeenteVanInschrijving'] and data[index]._row['region'] is not bsn['GemeenteVanInschrijving'].Werkelijk:
                    exporter.updaterecord('region', data[index]._row['id'], bsn['GemeenteVanInschrijving'].Werkelijk)
                if bsn['Postcode'].Werkelijk:
                    postal_code_int = int(bsn['Postcode'].Werkelijk[:4])
                    if postal_code_int and data[index]._row['postal_code_digits'] != postal_code_int:
                        exporter.updaterecord('postal_code_digits', data[index]._row['id'], postal_code_int)
                if bsn['Geslachtsaanduiding'] and data[index]._row['gender'] is not bsn['Geslachtsaanduiding'].Werkelijk.lower():
                    exporter.updaterecord('gender', data[index]._row['id'], bsn['Geslachtsaanduiding'].Werkelijk.lower())
        except ValueError:  # bsn voldoet niet aan formaat
            pass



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
        "version",
        "validated",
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
            'bsn_surname',
            'registrant',
            'datetime'
        ]
    else:
        decrypted_fields = [
            'date_of_vaccination',
            'note',
            'location',
            'registrant',
            'datetime'
        ]

    print()

    for index, record in enumerate(data):
        print("---- [ Result #{:<8} {}] ".format(index, "-" * 52))
        for field in fields:
            value = record.get_field(field)
            print("{:<40} | {}".format(field, value if value else "NULL"))
        if showprivate:
            for field in decrypted_fields:
                value = record.get_decrypted(field)
                print("{:<40} | {}".format("* " + field, value if value else "NULL"))
        print()

    print()
    print("Total records read from the database: {}, records remaining after filter: {}".format(amount_unfiltered, amount))
    logging.warning("Tools/check ended records read from the database: {}, records remaining after filter: {}".format(amount_unfiltered, amount))

    if too_many_results:
        print()
        print("<<<<<< Too many results, increase the limit ({}) or be more specific inn your query! >>>>>>".format(args.maximum))

    print()

    print("{}".format(sql))

    print()
