#!/bin/env python3
import json
import argparse
import csv
import io
from datetime import datetime, timedelta, date
from subprocess import PIPE, Popen  # nosec: import-subprocess
import re
import logging
import inspect
import random
import sys
import psycopg2
import nacl.secret
import nacl.hash
from nacl.encoding import Base64Encoder, HexEncoder

from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config
from app.harrie5.services.hsm import RetrieveHSMKey
from app.harrie5.utils.format import compute_identity_hash

_RE_ONLY_NUMBERS = re.compile(r'\D+')
_DATABASE_DATE_FORMAT = "%Y-%m-%dT%H:%i:%s"
_EXPORT_DATE_FORMAT = "%d-%m-%Y"

logging.basicConfig(format='%(levelname)s:%(message)s')
# Some modules tend to spew lots of (possibly private) data
# We'll set the loglevel to CRITICAL for those.
logging.getLogger("zeep").setLevel(logging.CRITICAL)
logging.getLogger("urllib3").setLevel(logging.CRITICAL)
logging.getLogger("requests").setLevel(logging.CRITICAL)


class Postcode2Service:
    table_columns = ["location", "postal_code_digits"]

    def __init__(self, myconn):
        self.conn = myconn
        self.locations = {}

        # Load translation table
        with self.conn.cursor() as cursor:
            cursor.execute(self.sql())
            for row_data in cursor.fetchall():
                row = dict(zip(self.table_columns, row_data))
                location = row[self.table_columns[0]]
                postcode = row[self.table_columns[1]]
                if location not in self.locations:
                    self.locations[location] = []
                self.locations[location].append(postcode)

    @classmethod
    def sql(cls):
        return "SELECT %s FROM public.locations;" % ", ".join(cls.table_columns)  # nosec: hardcoded_sql_expressions

    def location_to_postcode2(self, location: str) -> str:
        if location in self.locations:
            postcodes = self.locations[location]
            return postcodes[0] if len(postcodes) == 1 else postcodes[random.randint(0, len(postcodes) - 1)]  # nosec: random
        raise Exception("unknown location " + location)


class ChargeNumberService:
    table_columns = [
        "hpk_code",
        "product_name",
        "lot_number",
        "entry_date",
        "expiration_date",
        "created_at",
        "updated_at",
        "last_vaccination_number"
    ]

    def __init__(self, myconn):
        self.conn = myconn
        self.charge_numbers = []

        # Load table
        with self.conn.cursor() as cursor:
            cursor.execute(self.sql())
            for row_data in cursor.fetchall():
                row = dict(zip(self.table_columns, row_data))
                self.charge_numbers.append(row)
            self.conn.commit()

        self.by_lot_number = {row['lot_number']: row for row in self.charge_numbers}
        self.first_delivery = {
            row['lot_number']: row['entry_date']
            for row in self.charge_numbers
        }

    @classmethod
    def sql(cls):
        return "SELECT %s FROM public.vaccine_batches;" % ", ".join(cls.table_columns)  # nosec: hardcoded_sql_expressions

    def to_valid_lot_number(self, lot_number: str) -> str:
        if not lot_number:
            raise ValueError('cannot convert empty batch number to valid batch number')

        lot_number = lot_number.replace(" ", "")
        lot_number = lot_number.replace("EMO477", "EM0477")

        valid_alternatives = []
        for res in self.charge_numbers:
            if res['lot_number'] == lot_number:
                return lot_number

            # catch cases where people have entered '6795' --> EJ6795
            # 6795... moderna 300046795 --> 300046795
            if res['lot_number'].find(lot_number) >= 0:
                valid_alternatives.append(res['lot_number'])

            # 'Pfizer-BioNTech EJ6795'  --> EJ6795
            elif lot_number.find(res['lot_number']) >= 0:
                valid_alternatives.append(res['lot_number'])

        if not valid_alternatives:
            raise ValueError('could not recuperate batch number ("{}")'.format(lot_number))

        if len(valid_alternatives) == 1:
            return valid_alternatives[0]

        logging.warning('found %s valid alternatives for batch number %s', len(valid_alternatives), lot_number)
        return sorted(valid_alternatives, key=len)[0]

    def get_first_delivery_date(self, lot_number: str) -> date:
        return self.first_delivery[lot_number]

    def get_lot_number(self, lot_number: str) -> str:
        return self.by_lot_number[lot_number]['lot_number']

    def get_entry_date(self, lot_number: str) -> date:
        return self.by_lot_number[lot_number]['entry_date']

    def get_expiration_date(self, lot_number: str) -> date:
        return self.by_lot_number[lot_number]['expiration_date']

    def get_hpk_code(self, lot_number: str) -> str:
        return self.by_lot_number[lot_number]['hpk_code']

    def get_last_vaccination_number(self, lot_number: str) -> int:
        return self.by_lot_number[lot_number]['last_vaccination_number']


class ExportRow: #pylint: disable=too-many-instance-attributes
    table_columns = [
        "id",
        "external_id",
        "lot_number",
        "agb_code",
        "payload",
        "year_of_birth",
        "selection_criterion",
        "first_vaccination",
        "second_vaccination",
        "additional_vaccination",
        "vaccination_number",
        "type_of_identification",
        "booster"
    ]
    csv_columns_161 = [
        "bsn",
        "zorgnummer",
        "geboortedatum",
        "voornaam",
        "voorvoegsel",
        "geslachtsnaam",
        "postcode",
        "huisnummer",
        "toevoeging",
        "datum_toediening",
        "vaccinnaam",
        "batchnummer",
        "agb_code",
        "selectie_criterium",
        "boostercode"
    ]
    csv_columns_210 = [
        "cohort",
        "herkomst",
        "datum_toediening",
        "vaccinnaam",
        "batchnummer",
        "vaccination_number"
    ]

    @classmethod
    def sql(cls, dpv210, zkvi_dossier):
        return (" SELECT {}"  # nosec: hardcoded_sql_expressions
                " FROM vaccinations v"
                " WHERE type_of_identification IN ({})"
                " AND NOT EXISTS (SELECT vaccinations_id FROM exported WHERE vaccinations_id = v.id AND dpv210 = {})"
                " AND validated = TRUE;".format(", ".join(cls.table_columns),
                "'no-opt-in','bescas','sedula','zorgnummer'" if dpv210 else
                ("'dossier_vaccination'" if zkvi_dossier else "'bsn'"),
                "true" if dpv210 else "false"))

    def __init__(self, mybox: nacl.secret.SecretBox,  # pylint: disable=too-many-arguments
                 mybsn_service: BSNOpvragenService, mycharge_number_service: ChargeNumberService,
                 mypostcode2_service: Postcode2Service, row_data, first_ever):
        self._bsn_service = mybsn_service
        self._charge_number_service = mycharge_number_service
        self._postcode2_service = mypostcode2_service

        self._row = dict(zip(ExportRow.table_columns, row_data))
        self._box = mybox
        self._decrypted = self._decrypt()

        self.first_ever = first_ever
        self.failed = False

    def _decrypt(self) -> dict:
        payload = self._row['payload']
        nonce = Base64Encoder.decode(payload['nonce'])
        decrypted_json = self._box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        return json.loads(decrypted_json)

    def _encrypt(self, payload):
        payload = json.dumps(payload).encode()
        return self._box.encrypt(payload, encoder=HexEncoder).decode()

    def get_id(self):
        return self._row['id']

    def get_csv_column(self, col_name):
        try:
            method = getattr(self, f"_get_{col_name}")
            return method()
        except AttributeError:
            return ""

    def get_csv_row(self, dpv210):
        columns = self.csv_columns_210 if dpv210 else self.csv_columns_161
        return [self.get_csv_column(col_name) for col_name in columns]

    def validate(self):
        for name, method in inspect.getmembers(self, predicate=inspect.ismethod):
            if name.startswith("_validate_"):
                method()

    def rivm_opt_in(self):
        return self._get_rivm_opt_in()

    def get_log_values(self, document_version="CIMS-2.0"):
        oid = config['main']['oid']
        id_hash = compute_identity_hash(self.get_csv_column("bsn"),
            self.get_csv_column("geboortedatum"),
            self.get_csv_column("geslachtsnaam"))
        request = {
            "activity_code": "{},harrie-5,050001,'Export RIVM'".format(oid),
            "relation": "Geen",
            "user": "Automated Process",
            "user_role": "07",
            "source": "prod/harrie-5",
            "authorization": "Geen",
            "consent_profile": "Geen bijzonderheden",
            "access_control": [True, True, True, False],
            "data": {
                "id": self.get_id(),
                "export_system_version": config['main']['version'],
                "export_document_version": document_version
            }

        }
        return [id_hash, "automated export", self._encrypt(request), "050001", "READ", True, self.failed]

    def _get_bsn(self):
        return self._decrypted['bsn']

    def _get_rivm_opt_in(self):
        return self._decrypted['rivm_opt_in']

    def _get_geboortedatum(self):
        if 'date_of_birth' in self._decrypted and len(self._decrypted['date_of_birth']) == 10:
            bdate = self._decrypted['date_of_birth'].replace('-', '')
        else:
            bsn = self._bsn_service.request(self._decrypted['bsn'].zfill(9))
            if bsn['Geboortedatum'] is None:
                raise ValueError('BSN response does not contain date of birth')
            bdate = bsn['Geboortedatum'].Werkelijk

        # This looks not so smart, but we are falsifying data because coronacheck does correct this at the end.
        day = f"{bdate[-2:]}"
        day = "01" if day == "00" else day
        month = f"{bdate[4:6]}"
        month = "01" if month == "00" else month
        year = f"{bdate[:4]}"
        return f"{day}-{month}-{year}"

    def _get_geboortejaar(self):
        return self._decrypted['year_of_birth']

    def _get_geslachtsnaam(self):
        return self._decrypted['surname']

    def _get_datum_toediening(self):
        mydate = self._decrypted['date_of_vaccination']
        return f"{mydate[-2:]}-{mydate[5:7]}-{mydate[:4]}"

    def _get_vaccinnaam(self):
        lot_number = self._get_batchnummer()
        return self._charge_number_service.get_hpk_code(lot_number)

    def _get_batchnummer(self):
        lot_number = self._charge_number_service.to_valid_lot_number(self._row['lot_number'])
        return lot_number

    def _get_agb_code(self):
        agb_code = self._row['agb_code']
        # Remove all non-digit characters and add leading zeros
        return '{0!s:>08}'.format(re.sub(_RE_ONLY_NUMBERS, "", agb_code))

    def _get_selectie_criterium(self):
        return self._row['selection_criterion']

    def _get_jab_date(self):
        return datetime.strptime(self._decrypted['date_of_vaccination'], "%Y-%m-%d").date()

    def _get_postcode2(self):
        return self._postcode2_service.location_to_postcode2(self._decrypted['location'])

    def _get_first_vaccination(self):
        return self._row["first_vaccination"]

    def _get_second_vaccination(self):
        return self._row["second_vaccination"]

    def _get_additional_vaccination(self):
        return self._row["additional_vaccination"]

    def _get_vaccination_number(self):
        if self._row["booster"]:
            return "BS{:02d}".format(self._row["booster"])
        return self._row["vaccination_number"]

    def _get_cohort(self):
        # Cohort 0: NULL value in geboortejaar
        # Cohort 1: < 40
        # Cohort 2: 40 t/m 59
        # Cohort 3: 60 >
        year_of_birth = self._row["year_of_birth"]
        cohort = 0 # Default value for when year of birth is NULL
        if isinstance(year_of_birth, int):
            date_of_first_vaccination = self._get_first_vaccination()
            date_of_second_vaccination = self._get_second_vaccination()
            date_of_vaccination = date_of_first_vaccination if date_of_first_vaccination else date_of_second_vaccination
            year_of_vaccination = date_of_vaccination.year
            age_of_person = year_of_vaccination - year_of_birth
            if age_of_person < 40:
                cohort = 1
            elif age_of_person <= 59:
                cohort = 2
            else: # 60+
                cohort = 3
        return cohort

    def _get_herkomst(self): # pylint: disable=too-many-return-statements
        vaccination_type = self._row["type_of_identification"]
        vaccination_location = self._decrypted["location"]
        if vaccination_type in ["bsn", "zorgnummer", "no-opt-in"]:
            return "NL"
        if vaccination_type in ["bescas", "sedula"]:
            if vaccination_location == "AR": # Aruba
                return "AW" # The DPV210 2.2 uses different abbreviations than are used in harrie-3...
            if vaccination_location == "BO": # Bonaire
                return "BO"
            if vaccination_location == "BO": # Bonaire
                return "BO"
            if vaccination_location == "CU": # Curacao
                return "CW"
            if vaccination_location == "SA": # Saba
                return "SA"
            if vaccination_location == "SE": # St. Eustatius
                return "SE"
            if vaccination_location == "SM": # St. Maarten
                return "SX"
            raise ValueError("Invalid bescas location " + vaccination_location)
        raise ValueError("Unsupported vaccination type " + vaccination_type)

    def _get_boostercode(self):
        if self._row["booster"]:
            return "BS{:02d}".format(self._row["booster"])
        return None

    def _validate_jab_after_delivery(self):
        lot_number = self._get_batchnummer()
        assert self._charge_number_service.get_first_delivery_date(lot_number) <= self._get_jab_date(), "Vaccination date before first delivery date"  # pylint: disable=line-too-long  # noqa: disable=E501  #nosec: assert_used

    def _validate_after_first_ever(self):
        assert self.first_ever <= self._get_jab_date(), "Vaccination done before first ever"  # nosec: assert_used

    def _validate_before_tomorrow(self):
        assert self._get_jab_date() < (datetime.now() + timedelta(days=1)).date(), "Vaccination date after tomorrow"  # pylint: disable=line-too-long  # noqa: disable=E501  # nosec: assert_used

    def _validate_vaccination_date_after_lot_entry(self):
        lot_number = self._get_batchnummer()
        assert self._get_jab_date() >= self._charge_number_service.get_entry_date(lot_number), "Vaccination date before lot delivery"  # pylint: disable=line-too-long  # noqa: disable=E501  # nosec: assert_used

    def requires_audit_log(self):
        vaccination_type = self._row["type_of_identification"]
        if vaccination_type == "bsn":
            return True
        if vaccination_type == "dossier_vaccination":
            return True
        return False

    # Validation disabled because Annejan:
    #    "We willen deze check toch liever niet aangezien we het liever gewoon aan RIVM melden."
    # def _validate_vaccination_date_before_lot_expiration(self):
    #    lot_number = self._get_batchnummer()
    #    assert self._get_jab_date() <= self._charge_number_service.get_expiration_date(lot_number), \
    #        "Vaccination date after lot expiration" # pylint: disable=line-too-long

    def _validate_vaccination_date_equal_to_encrypted_vaccination_date(self):
        first = self._get_first_vaccination()
        second = self._get_second_vaccination()
        additional = self._get_additional_vaccination()
        check = self._get_jab_date()

        fields = {
            "first": first,
            "second": second,
            "additional": additional
        }

        checked = 0
        for field in fields:
            value = fields[field]
            if not value:
                continue

            if value != check:
                raise Exception(f"{field} vaccination date doesn't match the encrypted vaccination date")

            checked+=1

        if checked == 0:
            raise Exception("Can not verify vaccination date: date of first, second and additional vaccination are all NULL!")


class Exporter: # pylint: disable=too-many-instance-attributes
    def __init__(self, mybox, myconn,   # pylint: disable=too-many-arguments
                 first_ever, mybsn_service: BSNOpvragenService,
                 mycharge_number_service: ChargeNumberService,
                 mypostcode2_service: Postcode2Service):
        self.box = mybox
        self.conn = myconn
        self.first_ever = first_ever
        self.bsn_service = mybsn_service
        self.charge_number_service = mycharge_number_service
        self.postcode2_service = mypostcode2_service
        self.log_values = []

    # pylint: disable=too-many-locals
    def export(self, myexported_at, dpv210, zkvi_dossier):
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
            cursor.execute(ExportRow.sql(dpv210, zkvi_dossier))
            rows = cursor.fetchall()
            self.conn.commit()
            for row_data in rows:
                try:
                    row = ExportRow(self.box, self.bsn_service, self.charge_number_service,
                                    self.postcode2_service, row_data, self.first_ever)
                    row.validate()
                    if zkvi_dossier and not row.rivm_opt_in():
                        logging.warning("could not export vaccination with id %s: not opt-in for export to RIVM", row_data[0])
                        continue
                    if row.requires_audit_log():
                        self.log_values.append(row.get_log_values())
                    csvwriter.writerow(row.get_csv_row(dpv210))
                    exported_ids.append(row.get_id())
                    amount += 1
                except Exception as error:  # pylint: disable=broad-except
                    error_string = str(error)
                    if len(error_string) > 512:
                        error_string = error_string[:512] + "..."
                    logging.warning("could not export vaccination with id %s: %s", row_data[0], error_string)

        csvfile.seek(0)
        if dpv210:
            output = "Header;CIMS210-1.0;{};{};{}\n".format(
                        config['create_csv']['rivm_supplier_identifier'],
                        myexported_at.strftime("%Y%m%d%H%M"),
                        amount)
        else:
            output = "Header;CIMS-2.0;{};{};{}\n".format(
                config['create_csv']['rivm_supplier_identifier'],
                myexported_at.strftime("%Y%m%d%H%M"),
                amount)
        for line in csvfile:
            output += line.strip() + "\n"

        return {
            "data": output,
            "ids": exported_ids,
            "total_rows": len(rows)
        }

    def mark(self, markids, markexported_at, recipient, initiator, is_dpv_210):  # pylint: disable=too-many-arguments
        """
        Mark records as exported and append audit log
        """
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(
                    "prepare insertexport as "
                    "INSERT INTO exported(vaccinations_id, exported_at, recipient, initiator, dpv210) "
                    "VALUES ($1, $2, $3, $4, $5);"
                )
                for markid in markids:
                    cursor.execute(
                        "execute insertexport (%s, %s, %s, %s, %s);",
                        (markid, markexported_at, recipient, initiator, "true" if is_dpv_210 else "false")
                    )
                if len(self.log_values) > 0:
                    for log_entry in self.log_values:
                        sql = """INSERT INTO audit_trails
                            (bsn_external, user_email, request, event_code, action_code, allowed_admin_view, failed)
                            VALUES ({})""".format(", ".join(['%s'] * len(log_entry))) + ";"
                        values = tuple(log_entry)
                        cursor.execute(sql, values)
            self.conn.commit()
        except Exception as error:  # pylint: disable=broad-except
            self.conn.rollback()
            raise Exception("Marking the exported records as exported failed!", error) from error


def encrypt(unencrypted_data, certificate):
    openssl_process = Popen(
        [config['DEFAULT']['openssl_bin'], 'cms', '-encrypt', '-aes-256-cbc', '-outform', 'pem', certificate],
        stdout=PIPE,
        stdin=PIPE,
        stderr=PIPE,
    )
    openssl_process.communicate(input=unencrypted_data.encode('utf-8'))
    openssl_process.stdin.close()  # End of input
    openssl_process.wait()  # Wait for process to end
    output = openssl_process.communicate()  # Read encrypted data from stdout of the openssl process
    errorcode = output[1].decode('utf-8')
    if len(errorcode) > 0:
        raise Exception("OpenSSL returned an error", errorcode)
    if openssl_process.returncode != 0:
        raise Exception("OpenSSL returned a non zero return code", openssl_process.returncode)
    encrypted_data = output[0].decode('utf-8')
    return encrypted_data


# pylint: disable=too-many-locals, too-many-branches, too-many-statements
def main():
    parser = argparse.ArgumentParser(prog='Create CSV export')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument('-e', '--encrypt', help='Encrypt the output', action='store_true')
    parser.add_argument('-E', '--certificate', help='Path to an encryption certificate', default=None,
                        type=str, required=False)
    parser.add_argument('-i', '--initiator', help='Initiator of the export action', default='not specified', type=str)
    parser.add_argument('-r', '--recipient', help='Recipient of the exported data', default='not specified', type=str)
    parser.add_argument('-o', '--output',
                        help='File to which the exported data will be written (default: BRBA-B0001-YYYYMMDDhhmm.csv[.smime])',
                        default=None, type=str, required=False)
    parser.add_argument('-n', '--dpv210', help='Export DPV210 v2.2 file', action='store_true')
    parser.add_argument('-V', '--volgnummer', help='Volgnummer voor DPV210 export', default=None, type=str, required=False)
    parser.add_argument('-d', '--dossier', help='DPV161 export van ZKVI dossier vaccinaties', action="store_true")
    args = parser.parse_args()
    config.read_file(args.config)  # Load configuration file into the global configuration object

    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)

    first_ever = datetime.strptime(config['main']['first_vaccination_date'], "%Y-%m-%d").date()

    encryption_cert = None  # pylint: disable=invalid-name
    if args.encrypt:
        if args.certificate:
            encryption_cert = args.certificate
        else:
            encryption_cert = config['export']['certificate']
    elif args.certificate:
        print("Error: encryption certificate provided but encryption disabled, please use -E only in combination with -e")
        sys.exit(1)

    if args.volgnummer:
        volgnummer = int(args.volgnummer)
        if volgnummer > 999 or volgnummer < 0:
            print("Error: volgnummer not in range (000-999)")
            sys.exit(1)
        volgnummer = "_{:03d}".format(volgnummer)
        if not args.dpv210:
            print("Warning: volgnummer is only available for DPV210 exports")
        if args.output:
            print("Warning: custom output filename set, volgnummer ignored")
    else:
        volgnummer = ""

    if args.dossier and args.dpv210:
        print("Error: options -d and -n can't be used at the same time")
        sys.exit(1)

    # Load keys
    _, key = RetrieveHSMKey().rawkey_from_file(filename_ini_value='encrypt_key_file')
    box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)

    conn = psycopg2.connect(**{
        k: v
        for k, v
        in config['database'].items()
        if k not in config.defaults()
    })

    exporter = Exporter(box, conn, first_ever, BSNOpvragenService(), ChargeNumberService(conn), Postcode2Service(conn))
    exported_at = datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo)
    exported_res = exporter.export(exported_at, args.dpv210, args.dossier)
    data, ids, total_vaccinations = exported_res['data'], exported_res['ids'], exported_res['total_rows']

    if encryption_cert:
        data = encrypt(data, encryption_cert)  # pylint: disable=invalid-name

    if args.dpv210:
        default_filename = "{}_{}{}.csv{}".format(
                                                        config['create_csv']['filename_dpv210'],
                                                        exported_at.strftime("%Y%m%d%H%M%S"),
                                                        # pylint: disable=invalid-name
                                                        volgnummer,
                                                        ".smime" if encryption_cert else "")


    else:
        default_filename = "{}-{}-{}.csv{}".format(
                                                        "ZKVI" if args.dossier else "BRBA",
                                                        config['create_csv']['filename_default'],
                                                        # pylint: disable=invalid-name
                                                        exported_at.strftime("%Y%m%d%H%M"),
                                                        ".smime" if encryption_cert else "")

    output_filename = args.output if args.output else default_filename

    with open(output_filename, "w") as output_file:
        output_file.write(data)

    exporter.mark(ids, exported_at, args.initiator, args.recipient, args.dpv210)

    print(output_filename)

    exported_count = len(ids)
    missed_vaccinations_export = total_vaccinations - exported_count
    logger.info('Exported %s records.', exported_count)
    if missed_vaccinations_export > 0:
        logging.warning('Could not export all vaccinations, missed rows: %s', missed_vaccinations_export)


if __name__ == '__main__':
    main()
