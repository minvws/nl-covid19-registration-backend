#!/bin/env python3

import copy
import json
import argparse
import logging
import getpass
from logging.handlers import SysLogHandler  # noqa: F401
from logging import Formatter
import nacl.secret
import nacl.hash
from nacl.encoding import Base64Encoder, HexEncoder

import app.harrie5.modules  # pylint: disable=unused-import #noqa: F401 Need to import modules because of circular dependencies

from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.utils.format import compute_identity_hash
from app.harrie5.cli.logevent import LogEvent
from app.harrie5.modules.dbservice import DatabaseService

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
        "additional_vaccination",
        "booster",
        "vaccination_number",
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
        "registrant",
        "cims_id",
        "export_row_sha256",
    ]

    @classmethod
    def sql(cls, mysearch, myamount, is_exported=None):
        wheres = []
        for item in copy.copy(mysearch):
            if isinstance(mysearch[item], tuple):
                wheres += ["{} ".format(item) + "in %s"]
            else:
                wheres += ["{} ".format(item) + ("is null" if mysearch[item] == 'null' else "= %s")]
            if mysearch[item] == 'null':
                del mysearch[item]

        if is_exported is not None:
            wheres += [
                (" " if is_exported else "NOT ")
                + "EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id)"
            ]

        wheres += ["version is not null"]

        return (
            "SELECT {} FROM vaccinations v LEFT JOIN exported ON exported.vaccinations_id = v.id {}{} "
            "ORDER BY id ASC LIMIT {};".format(
                ", ".join(cls.table_columns), "WHERE " if wheres else "", " AND ".join(wheres), myamount
            ),
            mysearch,
        )

    def __init__(self, mybox: nacl.secret.SecretBox, mybsn_service: BSNOpvragenService, row_data):
        self._bsn_service = mybsn_service
        self.row = dict(zip(Row.table_columns, row_data))
        self.decrypted = self._decrypt(mybox)

    def _decrypt(self, mybox) -> dict:
        payload = self.row['payload']
        nonce = Base64Encoder.decode(payload['nonce'])
        decrypted_json = mybox.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        return json.loads(decrypted_json)

    def get_field(self, myfield):
        return self.row[myfield]

    def get_decrypted(self, myfield):
        return self.decrypted.get(myfield, False)

    def check_bsn_online(self):
        # Dit moet hier, want anders heeft die nog geen config
        # Onderstaande variable bijwerken als je het toch weer naar boven hebt gedaan en het ging stuk.
        # hourswasted = 2
        from app.harrie5.plugins.bsn import validate as BSNValidate  # pylint: disable=import-outside-toplevel

        try:
            return BSNValidate(
                self.decrypted['bsn'],
                self.decrypted['surname'],
                self.decrypted['date_of_birth'],
                self.row["type_of_identification"],
            )
        except Exception as error:  # pylint: disable=broad-except
            return False, str(error)


class Query:
    # pylint: disable=too-many-arguments, redefined-outer-name
    def __init__(self, mykeyid, mybox, db_service: DatabaseService, mybsn_service: BSNOpvragenService, audit_box):
        self.keyid = mykeyid
        self.box = mybox
        self.audit_box = audit_box
        self.db_service = db_service
        self.bsn_service = mybsn_service
        self.updated_hashes = set()

    def export(self, mysearch, myamount, is_exported):
        rows = []

        mysql, mysearch = Row.sql(mysearch, myamount, is_exported)
        values = tuple(mysearch.values())

        results = self.db_service.execute_query(mysql, value_map=values)
        for row_data in results:
            try:
                rows.append(Row(self.box, self.bsn_service, row_data))
            except Exception as error:  # pylint: disable=broad-except
                logging.warning("could not process vaccination with id %s: %s", row_data[0], str(error))
        return rows

    def updaterecord(self, myfield, primaryid, validated):
        query = "UPDATE vaccinations set %s = %s where id = %s"
        self.db_service.execute_query(query, value_map=(myfield, validated, primaryid))

    def nen_log(self):
        oid = config['main']['oid']

        event_code = "070001"
        request = {
            "relation": "Geen",
            "user": getpass.getuser(),
            "activity_code": "{},Harrie-5,{},'{}'".format(oid, event_code, "aanvullen geboortejaar + postcode4"),
            "activity": "Reparatieslag, aanvulling van data",
            "user_role": config['Logging']['user_role'],
            "source": f"{config['DEFAULT']['app_env']}/{config['DEFAULT']['app_name']}",
            "authorization": "VPN+SSH-login",
            "consent_profile": "Noodknop",
            "access_control": "FFFT",
            "data": len(self.updated_hashes),
        }
        enc_request = self.audit_box.encrypt(json.dumps(request).encode(), HexEncoder).decode()
        keys = []
        all_values = []
        for id_hash in self.updated_hashes:
            values = {
                "user_email": None,
                "request": enc_request,
                "event_code": event_code,
                "action_code": "UPDATE",
                "allowed_admin_view": True,
                "bsn_external": id_hash,
            }
            all_values.append(values.values())
            if not keys:
                keys = values.keys()
        log_sql = "INSERT INTO audit_trails {} VALUES ".format(", ".join(keys))
        j = len(self.updated_hashes)
        for i in range(0, j):
            log_sql += "({})".format(", ".join(['%s'] * len(keys)))
            if i != j - 1:
                log_sql += ","
        log_sql += ";"

        self.db_service.execute_query(log_sql, value_map=all_values)


def filter_decrypted(mydata, mysearch):
    output = []
    for entry in mydata:
        skip = False
        for myfield in mysearch:
            if not entry.get_decrypted(myfield) == mysearch[myfield]:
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
    parser.add_argument(
        '-u', '--uncheckedrecords', help='only unchecked records', default=None, type=str, required=False
    )
    parser.add_argument('-U', '--updatevalided', help='Update validated (needs -x explicitly set)', action='store_true')
    parser.add_argument('-E', '--exported', help='Only return exported records', action='store_true')
    parser.add_argument('-N', '--notexported', help='Only return non-exported records', action='store_true')
    parser.add_argument('-i', '--id', help='Database identifier', default=None, type=int, required=False)
    parser.add_argument('--idfromfile', help='Database identifier', default=None, type=str, required=False)
    parser.add_argument('-e', '--external', help='UUID', default=None, type=str, required=False)
    parser.add_argument('-l', '--lot', help='Lot number', default=None, type=str, required=False)
    parser.add_argument('-v', '--vaccinename', help='Vaccine name', default=None, type=str, required=False)
    parser.add_argument('-a', '--applicator', help='Applicator', default=None, type=str, required=False)
    parser.add_argument('-A', '--agb', help='AGB-code', default=None, type=str, required=False)
    parser.add_argument('-s', '--selection', help='Selection criterion', default=None, type=int, required=False)
    parser.add_argument('-y', '--year', help='Year of birth', default=None, type=str, required=False)
    parser.add_argument('-p', '--postal', help='Postal code digits', default=None, type=int, required=False)
    parser.add_argument('-1', '--first', help='First vaccination (YYYY-MM-DD)', default=None, type=str, required=False)
    parser.add_argument(
        '-2', '--second', help='Second vaccination (YYYY-MM-DD)', default=None, type=str, required=False
    )
    parser.add_argument(
        '-ad', '--additional', help='Additional vaccination (YYYY-MM-DD)', default=None, type=str, required=False
    )
    parser.add_argument('-nu', '--number', help='Vaccination number', default=None, type=str, required=False)
    parser.add_argument('-g', '--gender', help='Gender', default=None, type=str, required=False)
    parser.add_argument(
        '-P',
        '--locationpostal',
        help='Postal code digits of vaccination location',
        default=None,
        type=int,
        required=False,
    )
    parser.add_argument('-C', '--city', help='City', default=None, type=str, required=False)
    parser.add_argument('-r', '--region', help='Region', default=None, type=str, required=False)
    parser.add_argument('-I', '--identification', help='Type of identification', default=None, type=str, required=False)
    parser.add_argument('-R', '--registrant', help='Email of the registrant', default=None, type=str, required=False)
    parser.add_argument('--cims_id', help='CIMS id', default=None, type=str, required=False)
    parser.add_argument('-t', '--createdat', help='Created at timestamp', default=None, type=str, required=False)
    parser.add_argument('-T', '--updatedat', help='Updated at timestamp', default=None, type=str, required=False)
    # Decrypted fields
    parser.add_argument('-b', '--bsn', help='BSN (decrypted) will be read from input', action='store_true')
    parser.add_argument('-z', '--zorgnummer', help='Zorgnummer (decrypted)', action='store_true')
    parser.add_argument(
        '-V',
        '--dateofvaccination',
        help='Date of vaccination (YYYY-MM-DD) (decrypted)',
        default=None,
        type=str,
        required=False,
    )
    parser.add_argument(
        '-B', '--dateofbirth', help='Date of birth (YYYY-MM-DD) (decrypted)', default=None, type=str, required=False
    )
    parser.add_argument('-n', '--note', help='Note (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-S', '--surname', help='Surname (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-L', '--location', help='Location (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-D', '--dossierid', help='Dossier ID (decrypted)', default=None, type=str, required=False)
    parser.add_argument(
        '--ticket',
        help="Verwijzing naar een ticket in welk kader de inzage of mutatie wordt gedaan.",
        default=None,
        type=str,
        required=False,
    )

    args = parser.parse_args()
    config.read_file(args.config)  # Load configuration file into the global configuration object
    database_service = DatabaseService(config)

    exported = True if args.exported else (False if args.notexported else None)
    showprivate = bool(args.showprivate)
    private = bool(args.private) or showprivate

    checkbsn = bool(args.checkbsn)
    updatevalided = bool(args.updatevalided)

    search = {}
    decrypted_search = {}

    searchlist = {
        "id": "id",
        "external_id": "external",
        "lot_number": "lot",
        "vaccine_name": "vaccinename",
        "applicator": "applicator",
        "agb_code": "agb",
        "selection_criterion": "selection",
        "year_of_birth": "year",
        "first_vaccination": "first",
        "second_vaccination": "second",
        "vaccination_number": "number",
        "gender": "gender",
        "postal_code_digits": "postal",
        "vaccination_location_postal_code_digits": "locationpostal",
        "city": "city",
        "region": "region",
        "type_of_identification": "identification",
        "validated": "uncheckedrecords",
        "additional_vaccination": "additional",
        "created_at": "createdat",
        "updated_at": "updatedat",
        "registrant": "registrant",
        "cims_id": "cims_id",
        "export_row_sha256": "export_row_sha256",
    }
    decsearchlist = {
        "date_of_vaccination": "dateofvaccination",
        "date_of_birth": "dateofbirth",
        "note": "note",
        "surname": "surname",
        "location": "location",
        "dossier_id": "dossierid",
    }

    # First the specials
    if args.idfromfile:
        # pylint: disable=consider-using-generator
        search["id"] = tuple(
            [x.rstrip() for x in open(args.idfromfile, "r").readlines()]
        )  # pylint: disable=consider-using-generator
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

    # Setup logging
    logger = logging.getLogger()  # Get the 'root' logger
    logger.setLevel(getattr(logging, config['main']['loglevel'].upper()))
    logHandler = SysLogHandler(facility=SysLogHandler.LOG_DAEMON, address=config['main']['loglocation'])
    logger.addHandler(logHandler)

    logHandler.setFormatter(Formatter(fmt=config['main']['logformat']))
    logging.warning(
        "Tools/check started in %s mode with search %s and private_search %s",
        "private" if private else "unprivileged",
        str(search),
        str(decrypted_search.keys()),
    )

    if showprivate:
        logging.warning("Tools/check showing private data.")

    # Load keys
    retrieve_hsm = RetrieveHSMKey()
    keyid, rawkey = retrieve_hsm.rawkey_from_file('encrypt_key_file')
    box = nacl.secret.SecretBox(rawkey.encode(), encoder=Base64Encoder)

    _, audit_rawkey = retrieve_hsm.rawkey_from_file('audit_db_key')
    audit_pubkey = nacl.public.PublicKey(audit_rawkey, encoder=Base64Encoder)
    audit_box = nacl.public.SealedBox(audit_pubkey)
    audit_encrypter = lambda x: audit_box.encrypt(x.encode('utf-8'), encoder=HexEncoder).decode()

    bsn_service = BSNOpvragenService()

    exporter = Query(keyid, box, database_service, bsn_service, audit_box)
    data = exporter.export(search, args.maximum + 1, exported)

    sql = Row.sql(search, args.maximum, exported)

    too_many_results = len(data) > args.maximum
    if too_many_results:
        _ = data.pop()

    amount_unfiltered = len(data)  # pylint: disable=invalid-name
    data = filter_decrypted(data, decrypted_search)

    if private:
        for index, value in enumerate(data):
            data[index].decrypted['bsn_date_of_birth'] = None
            data[index].decrypted['bsn_surname'] = None

    if checkbsn:
        for index, value in enumerate(data):
            data[index].row['bsn_checked'] = data[index].check_bsn_online()
            if updatevalided:
                if isinstance(data[index].row['bsn_checked'], bool) and data[index].row['bsn_checked']:
                    exporter.updaterecord('validated', data[index].row['id'], True)
                else:
                    exporter.updaterecord('validated', data[index].row['id'], False)

    if updatevalided or showprivate:
        for index, value in enumerate(data):
            try:
                before_fill_bsn = data[index].decrypted['bsn']
                after_fill = data[index].decrypted['bsn'].zfill(9)

                if before_fill_bsn != after_fill:
                    logging.warning(
                        'Found case with leading zero issues. Please report: %s', data[index].get_field('external_id')
                    )  # pylint: disable=line-too-long

                bsn = bsn_service.request(after_fill)
                if bsn['Geboortedatum'] is not None and bsn['Geslachtsnaam'] is not None:
                    data[index].decrypted['bsn_date_of_birth'] = bsn['Geboortedatum'].Werkelijk
                    data[index].decrypted['bsn_surname'] = bsn['Geslachtsnaam'].Werkelijk
                if updatevalided:
                    bsn_external = None  # pylint: disable=invalid-name
                    dob = data[index].decrypted.get('bsn_date_of_birth', None)
                    surname = data[index].decrypted.get('bsn_surname', None)
                    if dob and surname:
                        bsn_external = compute_identity_hash(after_fill, dob, surname)
                    exporter.updated_hashes.add(bsn_external)
                    if bsn['Woonplaatsnaam'] and data[index].row['city'] is not bsn['Woonplaatsnaam'].Werkelijk:
                        exporter.updaterecord('city', data[index].row['id'], bsn['Woonplaatsnaam'].Werkelijk)
                    if (
                        bsn['GemeenteVanInschrijving']
                        and data[index].row['region'] is not bsn['GemeenteVanInschrijving'].Werkelijk
                    ):  # pylint: disable=line-too-long
                        exporter.updaterecord('region', data[index].row['id'], bsn['GemeenteVanInschrijving'].Werkelijk)
                    if bsn['Postcode'].Werkelijk:
                        postal_code_int = int(bsn['Postcode'].Werkelijk[:4])
                        if postal_code_int and data[index].row['postal_code_digits'] != postal_code_int:
                            exporter.updaterecord('postal_code_digits', data[index].row['id'], postal_code_int)
                    if (
                        bsn['Geslachtsaanduiding']
                        and data[index].row['gender'] is not bsn['Geslachtsaanduiding'].Werkelijk.lower()
                    ):  # pylint: disable=line-too-long
                        exporter.updaterecord(
                            'gender', data[index].row['id'], bsn['Geslachtsaanduiding'].Werkelijk.lower()
                        )
            except ValueError:  # bsn voldoet niet aan formaat
                pass

    if exporter.updated_hashes:
        exporter.nen_log()

    amount = len(data)  # pylint: disable=invalid-name

    # Insert the audit trail into the database
    if private:
        ids = [row.row['external_id'] for row in data]
        while not args.ticket:
            args.ticket = input(
                'Personal data requested. Please enter the ticket number corresponding with this request:\n'
            )

        batch = None  # pylint: disable=invalid-name
        for external_id in ids:
            log_event = LogEvent(args, event_code='090001', config=config, external_id=external_id)
            sql, value_map = log_event.sql(audit_encrypter)

            if not batch:
                batch = database_service.create_batch(sql)
            batch.add_values(value_map)

        if batch:
            database_service.execute_batch(batch)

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
        "booster",
        "vaccination_number",
        "additional_vaccination",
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
        "registrant",
        "cims_id",
        "export_row_sha256",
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
            'firstname',
            'infix',
            'surname',
            'location',
            'bsn_date_of_birth',
            'bsn_surname',
            'datetime',
            'rivm_opt_in',
            'doctor_opt_in',
            'vaccination_complete',
            'dossier_id',
        ]
    else:
        decrypted_fields = [
            'date_of_vaccination',
            'note',
            'location',
            'datetime',
            'rivm_opt_in',
            'doctor_opt_in',
            'vaccination_complete',
            'dossier_id',
        ]

    print()

    for index, record in enumerate(data):
        print("---- [ Result #{:<8} ] {}".format(index, "-" * 52))
        for field in fields:
            value = record.get_field(field)
            print("{:<40} | {}".format(field, value if value else "NULL"))
        if showprivate:
            for field in decrypted_fields:
                value = record.get_decrypted(field)
                print("{:<40} | {}".format("* " + field, value if value else "NULL"))
        print()

    print()
    print(
        "Total records read from the database: {}, records remaining after filter: {}".format(amount_unfiltered, amount)
    )
    logging.warning(
        "Tools/check ended records read from the database: %s, records remaining after filter: %s",
        amount_unfiltered,
        amount,
    )  # pylint: disable=line-too-long

    if too_many_results:
        print()
        print(
            "<<<<<< Too many results, increase the limit ({}) or be more specific inn your query! >>>>>>".format(
                args.maximum
            )
        )  # pylint: disable=line-too-long

    print()

    print("{}".format(sql))

    print()
