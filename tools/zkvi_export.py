import argparse
import csv
import json
import io
import copy
from datetime import datetime
from pathlib import Path
from hashlib import sha256
import os

import requests
import psycopg2.extras
import nacl.secret
import nacl.public
import dict2xml
from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from pikepdf import Pdf, AttachedFileSpec


from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config
from app.harrie5.utils.format import compute_identity_hash
from tools.create_csv import ExportRow, Postcode2Service, ChargeNumberService  # pylint: disable=no-name-in-module


# pylint-disable: too-few-public-methods
class Writer:  # pylint: disable=too-few-public-methods
    def __init__(self, *outs):
        self.outs = outs

    def write(self, row_str):
        for lambda_f in self.outs:
            lambda_f(row_str)


class HashRow(ExportRow):
    @classmethod
    def sql_by_id(cls, vaccination_id: int):
        return (
            "SELECT {}"  # nosec: hardcoded_sql_expressions
            " FROM vaccinations v"
            " WHERE id = {};".format(
                ", ".join(cls.table_columns),
                vaccination_id
            )
        )


def set_hash(csv_str, row_id, hashes_dict) -> None:
    formatted_str = csv_str.strip('\r\n').encode()
    hashes_dict[row_id] = sha256(formatted_str).hexdigest()


def get_hpk_code_obj(lot_number: str, hpk_codes_p: dict) -> dict:
    for hpk_code_instance in hpk_codes_p:
        if hpk_code_instance['lot_number'] == lot_number:
            return hpk_code_obj
    return {
        "hpk_code": "-1",
        "product_name": "",
        "lot_number": "",
        "entry_date": "",
        "expiration_date": "",
        "vp": "",
        "mp": "",
        "ma": "",
        "total_doses": ""
    }


# Tested on release v2.15.10 (ZKVI)
if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='zkvi_export')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='./harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument(
        '-p', '--path', help='Path to backup to', default='./tools/'
    )
    args = parser.parse_args()
    config.read_file(args.config)
    connection = psycopg2.connect(
        **{k: v for k, v in config['database'].items() if k not in config.defaults()}
    )

    # Select 1000 joined records across the vaccinations, organisations and exported table
    # The offset is used to iterate over the entire database:
    # len(result) > 0 means the offset will be increased by 1000 and run again
    SQL = (
        "SELECT v.id, v.payload, o.agb_code, e.exported_at, v.lot_number, v.vaccine_name, v.applicator, e.dpv210 FROM"
        "(SELECT * FROM vaccinations ORDER BY vaccinations.id limit 1000) as v"
        # LEFT JOIN = only select organisations that have vaccinations
        " LEFT JOIN "
        "(SELECT agb_code from organisations limit 1000) as o "
        "ON v.agb_code = o.agb_code"
        " LEFT JOIN "
        "(SELECT exported_at, vaccinations_id, dpv210 from exported limit 1000) as e "
        "ON v.id = e.vaccinations_id "
        "ORDER BY v.id offset {};"
    )

    offset = 0  # pylint: disable=invalid-name
    real_dict_cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    real_dict_cursor.execute(SQL.format(offset))
    result = real_dict_cursor.fetchall()

    # Retrieve keys for decryption
    retrieve_hsm = RetrieveHSMKey()
    _, raw_key = retrieve_hsm.rawkey_from_file('encrypt_key_file')
    _, dossier_raw_key = retrieve_hsm.rawkey_from_file('dossier_db_key_priv')
    box = nacl.secret.SecretBox(raw_key.encode(), encoder=Base64Encoder)
    dossier_box = nacl.public.SealedBox(PrivateKey(dossier_raw_key, encoder=Base64Encoder))

    # Decrypt all dossier notes and insert them into a key value map
    real_dict_cursor.execute(
        'SELECT note, bsn_external FROM dossiers;'
    )
    dossiers = real_dict_cursor.fetchall()
    decrypted_dossiers = {}
    for dossier in dossiers:
        decrypted_note = dossier_box.decrypt(dossier['note'], encoder=Base64Encoder).decode()
        decrypted_dossiers[dossier['bsn_external']] = {
            'note': decrypted_note
        }

    # Decrypt payload of vaccinations and retrieve relevant note from decrypted dossiers if applicable
    for row in result:
        payload = row['payload']
        nonce = nacl.encoding.Base64Encoder.decode(payload['nonce'])
        decrypted_json = box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
        decrypted = json.loads(decrypted_json)
        dossier_bsn = compute_identity_hash(
            patient_bsn=decrypted['bsn'], date_of_birth=decrypted['date_of_birth'], surname=decrypted['surname']
        )
        for key, value in decrypted.items():
            row[key] = value

        # Everything is decrypted successfully but all vaccinations on acceptance have note='' so be aware this makes
        # verifying more difficult!
        # vaccination.note takes priority over dossier.note but is not always filled in
        # (vaccination.note is an encrypted field in the vaccination.payload blob)
        if 'note' not in row or not row['note']:
            try:
                row['note'] = decrypted_dossiers[dossier_bsn]['note']
            except KeyError:
                print(f'Could not find a dossier for vaccination with ID={row["id"]}')

    plaint_text_fields = [
        'agb_code', 'note', 'exported_at', 'vaccine_name', 'hpk_code', 'applicator'
    ]
    decrypted_fields = [
        'bsn', 'zorgnummer', 'firstname', 'infix', 'surname', 'date_of_birth', 'date_of_vaccination', 'location',
        'registrant', 'selection_criterion', 'registrant', 'export_row_sha256', 'lot_number'
    ]
    fields = plaint_text_fields + decrypted_fields
    written_vaccinations_amount = 0  # pylint: disable=invalid-name
    target_dirs = []

    get_hpk_codes = requests.get('https://hpkcode.nl/')
    hpk_codes = get_hpk_codes.json()['hpk_codes']

    while len(result) != 0:
        print('Exporting new batch of vaccinations.. Size: ', len(result))
        hashes = {}
        for row in result:
            if not row['dpv210'] or not row['exported_at']:
                # Retrieve columns required for hashing
                HASH_ROW_SQL = HashRow.sql_by_id(row['id'])
                # We need to use a different cursor here because of stuff in create_csv.py
                with connection.cursor() as cursor:
                    cursor.execute(HASH_ROW_SQL)
                    hash_row_sql_result = cursor.fetchall()
                    connection.commit()

                # Create row_instance necessary for hashing and insert the hash into the other row object
                first_ever = datetime.strptime(config['main']['first_vaccination_date'], "%Y-%m-%d").date()
                bsn_service = BSNOpvragenService()
                postcode_service = Postcode2Service(connection)  # pylint: disable=too-many-function-args
                charge_number_service = ChargeNumberService(connection)
                row_instance = ExportRow(
                    box,
                    bsn_service,
                    charge_number_service,
                    postcode_service,
                    hash_row_sql_result[0],
                    first_ever
                )
                csv_row = row_instance.get_csv_row(dpv210=False)
                csvfile = io.StringIO()
                wrapper = Writer(
                    csvfile.write,
                    lambda csv_row_str: set_hash(csv_row_str, row['id'], hashes)  # pylint: disable=undefined-loop-variable
                )
                csvwriter = csv.writer(wrapper, delimiter=';')
                csvwriter.writerow(csv_row)
                row['export_row_sha256'] = hashes[row['id']]

            # Not all vaccinations have the same fields in the encrypted blob. So for all fields that are in the
            # decrypt_fields but not in the decrypted blob, set a default
            for field in decrypted_fields:
                if field not in row:
                    row[field] = ''

            # Since we use csv.DictWriter we need to create a new object. Otherwise, it will complain about fields in
            # the row but that are not in the fieldnames (because of SQL query stuff)
            # The alternative would be to
            # use del() 3 times for 'payload', 'id', 'dpv210'
            hpk_code_obj = get_hpk_code_obj(row['lot_number'], hpk_codes)
            csv_row_obj = {
                'agb_code': row['agb_code'],
                'note': row['note'],
                'exported_at': row['exported_at'],
                'bsn': row['bsn'],
                'zorgnummer': row['zorgnummer'],
                'firstname': row['firstname'],
                'surname': row['surname'],
                'date_of_birth': row['date_of_birth'],
                'date_of_vaccination': row['date_of_vaccination'],
                'lot_number': row['lot_number'],
                'hpk_code': hpk_code_obj['hpk_code'],
                'location': row['location'],
                'vaccine_name': row['vaccine_name'],
                'applicator': row['applicator'],
                'selection_criterion': row['selection_criterion'],
                'registrant': row['registrant'],
                'export_row_sha256': row['export_row_sha256']
            }

            try:
                # Used to grab the resulting CSVs and use them to create PDFs later
                directory_name = args.path + csv_row_obj['agb_code']
                target_dirs.append(directory_name)

                if not os.path.isdir(directory_name):
                    os.mkdir(directory_name)
                file_string = directory_name + '/' + csv_row_obj['agb_code'] + '.csv'

                if os.path.isfile(file_string):
                    with open(file_string, "a", newline="") as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=fields, delimiter=';')
                        writer.writerow(csv_row_obj)
                        written_vaccinations_amount += 1
                else:
                    with open(file_string, "w", newline="") as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=fields, delimiter=';')
                        writer.writeheader()
                        writer.writerow(csv_row_obj)
                        written_vaccinations_amount += 1
            except BaseException as error:  # pylint: disable=broad-except
                print(f'Error when exporting vaccination with ID={row["id"]}')
                print(error)
        offset += 1000
        real_dict_cursor.execute(SQL.format(offset))
        result = real_dict_cursor.fetchall()
    connection.close()
    print(f'Done! Exported {written_vaccinations_amount} vaccinations to CSV.')

    # Create PDF from CSV
    for exported_csv_dir in target_dirs:
        read_file = None  # pylint: disable= invalid-name
        for file in os.listdir(exported_csv_dir):
            if file.endswith('.csv'):
                read_file = file
                break

        LIST_STYLE = TableStyle(
            [('LINEABOVE', (0, 1), (-1, 1), 2, colors.green),
             ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
             ('BOX', (0, 0), (-1, -1), 0.25, colors.black)]
        )

        with open(exported_csv_dir + '/' + read_file, 'r') as f:
            reader = csv.DictReader(f, delimiter=';')
            for row in reader:
                json_obj = {
                    "resourceType": "Immunization",
                    "id": row['export_row_sha256'],
                    "contained": [
                        {
                            "resourceType": "Medication",
                            "id": hpk_code_obj["hpk_code"],
                            "meta": {
                                "profile": [
                                    "https://fhir.devdays.com/R4/StructureDefinition/ImmunizationProfile"
                                ]
                            },
                            "identifier": [
                                {
                                    "system": "https://hpkcode.nl/"
                                }
                            ],
                            "code": {
                                "coding": [
                                    {
                                        "system": "http://snomed.info/sct",
                                        "code": hpk_code_obj["vp"]
                                    }
                                ]
                            },
                            "batch": {
                                "lotNumber": hpk_code_obj["hpk_code"],
                                "expirationDate": hpk_code_obj["expiration_date"]
                            }
                        },
                        {
                            "resourceType": "Encounter",
                            "id": "prik-moment",
                            "status": "finished",
                            "class": {
                                "code": "AMB"
                            },
                            "subject": {
                                "identifier": {
                                    "system": "http://fhir.nl/fhir/NamingSystem/bsn",
                                    "value": row["bsn"]
                                }
                            },
                            "location": [
                                {
                                    "location": {
                                        "reference": "#ziekenhuis"
                                    }
                                }
                            ]
                        },
                        {
                            "resourceType": "Location",
                            "id": "ziekenhuis",
                            "type": [
                                {
                                    "coding": [
                                        {
                                            "system": "https://www.vektis.nl/agb-register/zoeken",
                                            "code": row["agb_code"]
                                        }
                                    ]
                                }
                            ]
                        }
                    ],
                    "patient": {
                        "identifier": {
                            "system": "http://fhir.nl/fhir/NamingSystem/bsn",
                            "value": row["bsn"]
                        }
                    },
                    "occurrenceDateTime": row["date_of_vaccination"],
                    "doseQuantity": {
                        "value": 1
                    },
                    "performer": [
                        {
                            "actor": {
                                "display": row["registrant"]
                            }
                        }
                    ]
                }

                # Create exported json file
                with open(exported_csv_dir + '/' + row['bsn'] + '.json', 'w', encoding='utf-8') as json_file:
                    json.dump(json_obj, json_file, ensure_ascii=False, indent=4)
                exported_csv_dir_copy = copy.deepcopy(exported_csv_dir)

                # Create exported xml file
                with open(exported_csv_dir_copy + '/' + row['bsn'] + '.xml', 'w', encoding='utf-8') as xml_file:
                    xml_file.write(dict2xml.dict2xml(json_obj, exported_csv_dir + '/' + row['bsn']))

                # Because the dict2xml library doesn't allow for root object naming, so we need to do this to have
                # the correct root element.
                with open(exported_csv_dir_copy + '/' + row['bsn'] + '.xml', mode='r') as written_xml_file:
                    rewritten_xml = written_xml_file.read().replace(
                        f'<_._tools_{row["agb_code"]}_{row["bsn"]}>', '<Immunization xmlns="http://hl7.org/fhir">'
                    )
                    rewritten_xml = rewritten_xml.replace(
                        f'</_._tools_{row["agb_code"]}_{row["bsn"]}>', '</Immunization>'
                    )

                with open(exported_csv_dir_copy + '/' + row['bsn'] + '.xml', mode='w') as old_xml_file:
                    old_xml_file.write(rewritten_xml)

                # Create the PDF table and write it to disk
                data = [['Key', 'Value'], [key, value]]  # pylint: disable=undefined-loop-variable
                for key, value in row.items():
                    data.append([key, value])
                pdf_file = SimpleDocTemplate(exported_csv_dir + '/' + row['bsn'] + '.pdf', pagesize=letter)
                table = Table(data=data, style=LIST_STYLE)
                pdf_file.build([table])

    # Attach the resulting .json and .xml to the PDF
    for exported_csv_dir in target_dirs:
        read_file = None  # pylint: disable=invalid-name
        for file in os.listdir(exported_csv_dir):
            if file.endswith('.pdf'):
                pdf = Pdf.open(exported_csv_dir + '/' + file, allow_overwriting_input=True)
                json_file = AttachedFileSpec.from_filepath(pdf, Path(f'{exported_csv_dir}/{file[:-4]}.json'))
                xml_file = AttachedFileSpec.from_filepath(pdf, Path(f'{exported_csv_dir}/{file[:-4]}.xml'))
                pdf.attachments[f'{file[:-4]}.json'] = json_file
                pdf.attachments[f'{file[:-4]}.xml'] = xml_file
                pdf.save()
