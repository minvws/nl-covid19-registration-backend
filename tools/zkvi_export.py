"""
Vaccination Data Exporter

This module exports vaccination data from a PostgreSQL database, decrypts personal data,
enriches records with additional information, retrieves HPK codes, and writes the results
to CSV files organized by healthcare provider codes (AGB codes).

The module comprises several functions, each with a specific role in the data retrieval, transformation, and export
process. It is intended to be used as a script that is executed with command-line arguments to specify configuration and
output options.

The process includes the following steps:
- Connect to the database using provided configuration.
- Decrypt notes and other sensitive data within the database.
- Fetch and process vaccination records in batches.
- Enrich each record with decrypted and additional data.
- Fetch HPK codes and append to vaccination records.
- Write records to CSV files, creating directories per AGB code if needed.
- Handle errors and exceptions during data processing and file writing.
- Provide console output for progress monitoring and error reporting.
- Close the database connection and output the total count of exported records.

Usage:
    The script is intended to be run from the command line with appropriate arguments for configuration and output
    directory. It expects a PostgreSQL database to be accessible with the necessary structure and encryption keys to be
    provided for data decryption.

    Example command:
    python -m tools.zkvi_exporty --config ./config.ini --path ./output_directory

Output:
- Multiple CSV files, one per AGB code, containing processed and enriched vaccination data.

Dependencies:
    This module requires a number of external libraries and services:
    - psycopg2 and psycopg2.extras for PostgreSQL database interaction.
    - pynacl for encryption and decryption of data.
    - requests for fetching HPK codes from a remote service.
    - os, sys, and argparse for file system interactions and command-line argument parsing.
    - json and csv for data serialization and deserialization.

Environment:
    The script must be run in an environment where Python 3.x is available and all the required external libraries
    are installed. It also requires network access to fetch HPK codes and file system permissions to read from and
    write to the specified paths.

Note:
    This module is designed with the expectation that the underlying database schema and the format of encrypted data
    will not change frequently. In case of changes, the module may require updates to its decryption and data handling
    logic.
"""

import argparse
import csv
import json
import io
from hashlib import sha256
import os
import sys
import requests
import psycopg2.extras
import nacl.secret
import nacl.public
from nacl.encoding import Base64Encoder
from nacl.public import PrivateKey

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.config import config
from app.harrie5.utils.format import compute_identity_hash
from tools.create_csv import ExportRow, Postcode2Service, ChargeNumberService  # pylint: disable=no-name-in-module

BATCH_SIZE = 1000
# Select BATCH_SIZE joined records across the vaccinations, organisations and exported table
# The offset is used to iterate over the entire database:
# len(result) > 0 means the offset will be increased by BATCH_SIZE and run again
SQL_QUERY = (
    "SELECT v.id AS be_row_id, v.payload, o.agb_code, o.label AS agb_name, e.exported_at AS rivm_exported_at, "
    "v.lot_number, v.vaccine_name, e.dpv210, v.vaccination_number, v.selection_criterion, "
    "v.created_at AS be_creation, v.version AS zkvi_version FROM"
    " vaccinations as v"
    # LEFT JOIN = only select organisations that have vaccinations
    " LEFT JOIN "
    " organisations as o "
    " ON v.agb_code = o.agb_code"
    " LEFT JOIN "
    " exported as e "
    " ON v.id = e.vaccinations_id "
    " ORDER BY v.id LIMIT {batch_size} offset {offset};"
)

DECRYPTED_FIELDS = [
    'bsn',  #  0
    'firstname',  #  1
    'infix',  #  2
    'surname',  #  3
    'date_of_birth',  #  4
    'date_of_vaccination',  #  5
    'location',  #  6
    'registrant',  #  7
    'export_row_sha256',  #  8
    'lot_number',  #  9
    'rivm_opt_in',  # 10
]

PLAINTEXT_FIELDS = [
    'agb_code',  #  0
    'agb_name',  #  1
    'note',  #  2
    'rivm_exported_at',  #  3
    'vaccine_name',  #  4
    'hpk_code',  #  5
    'vaccination_number',  #  6
    'selection_criterion',  #  7
    'be_creation',  #  8
    'zkvi_version',  #  9
    'be_row_id',  # 10
]

FIELDS = [
    PLAINTEXT_FIELDS[0],  # AGB Code
    PLAINTEXT_FIELDS[1],  # AGB Name
    DECRYPTED_FIELDS[0],  # BSN
    DECRYPTED_FIELDS[1],  # Firstname
    DECRYPTED_FIELDS[2],  # Infix
    DECRYPTED_FIELDS[3],  # Surname
    DECRYPTED_FIELDS[4],  # Date of Birth
    DECRYPTED_FIELDS[6],  # Location
    PLAINTEXT_FIELDS[7],  # Selection criterion
    DECRYPTED_FIELDS[10],  # RIVM opt-in
    DECRYPTED_FIELDS[5],  # Date of Vaccination
    PLAINTEXT_FIELDS[5],  # HPK code
    PLAINTEXT_FIELDS[4],  # Vaccine name
    DECRYPTED_FIELDS[9],  # Lot number
    PLAINTEXT_FIELDS[6],  # Vaccination number
    PLAINTEXT_FIELDS[2],  # Note
    DECRYPTED_FIELDS[7],  # Registrant
    PLAINTEXT_FIELDS[3],  # RIVM exported_at
    DECRYPTED_FIELDS[8],  # RIVM SHA256
    PLAINTEXT_FIELDS[10],  # Backend DB record ID
    PLAINTEXT_FIELDS[8],  # Backend DB created_at
    PLAINTEXT_FIELDS[9],  # ZKVI version
]


class Writer:  # pylint: disable=too-few-public-methods
    """
    A simple writer class that allows writing a row string to arbitrary output functions.
    """

    def __init__(self, *outs):
        """
        Initialize the Writer with a tuple of output functions.

        :param outs: A tuple of lambda functions or other callable objects that take a single string argument.
        """
        self.outs = outs

    def write(self, row_str):
        """
        Write a row string to all specified outputs.

        :param row_str: A string representing the row to be written.
        """
        for lambda_f in self.outs:
            lambda_f(row_str)


class HashRow(ExportRow):
    """
    A class derived from ExportRow specifically for handling the creation of hashed rows in CSV format.
    """

    @classmethod
    def sql_by_id(cls, vaccination_id: int):
        """
        Generate SQL to retrieve row data by vaccination ID.

        :param vaccination_id: ID of the vaccination record to be retrieved.
        :return: A SQL string.
        """
        return (
            "SELECT {}"  # nosec: hardcoded_sql_expressions
            " FROM vaccinations v"
            " WHERE id = {};".format(", ".join(cls.table_columns), vaccination_id)
        )


def set_hash(csv_str, row_id, hashes_dict) -> None:
    """
    Compute the SHA256 hash for a given CSV string and associate it with the row_id in a dictionary.

    This function takes a CSV string, strips it of carriage return and newline characters, encodes it into bytes,
    then computes the SHA256 hash and stores it in the provided dictionary using the row_id as the key.

    Parameters:
    - csv_str (str): A string in CSV format.
    - row_id (int): The identifier of the row, used as a key in the dictionary.
    - hashes_dict (dict): The dictionary where the {row_id: hash} pairs are stored.

    Returns:
    - None: This function does not return a value. It updates the hashes_dict in place.
    """
    formatted_str = csv_str.strip('\r\n').encode()
    hashes_dict[row_id] = sha256(formatted_str).hexdigest()


def get_hpk_code_obj(lot_number: str, hpk_codes_p: dict) -> dict:
    """
    Retrieve an HPK code object from a provided list of codes based on the lot number.

    Parameters:
    - lot_number (str): The lot number to be matched against the HPK codes.
    - hpk_codes_p (dict): A dictionary containing HPK code objects.

    Returns:
    - dict: The HPK code object if found; otherwise, returns a dictionary with empty default values.
    """
    for hpk_code_instance in hpk_codes_p:
        if hpk_code_instance['lot_number'] == lot_number:
            return hpk_code_instance
    return {
        "hpk_code": "-1",
        "product_name": "",
        "lot_number": "",
        "entry_date": "",
        "expiration_date": "",
        "vp": "",
        "mp": "",
        "ma": "",
        "total_doses": "",
    }


def enrich_from_brp(row, bsn_service):
    """
    Get name(s) from BRP for broken records (in practice data from version 2.11.1)
    """
    data = bsn_service.request(row['bsn'])
    row['firstname'] = data['Voornamen'].Werkelijk
    row['infix'] = data['VoorvoegselGeslachtsnaam'].Werkelijk
    row['surname'] = data['Geslachtsnaam'].Werkelijk


def enrich_hash(row, connection, box, hashes, bsn_service):
    """
    Retrieve additional data for hashing, perform the hash computation, and add the hash to a row.

    This function executes an SQL query to fetch additional data needed to compute the hash of a row. Then, it creates
    an `ExportRow` instance, computes the hash, and finally adds the hash value to the original row under the key
    'export_row_sha256'.

    Parameters:
    - row (dict): The row data containing vaccination information.
    - connection (psycopg2.connection): Active database connection object.
    - box (nacl.secret.SecretBox or nacl.public.Box): The cryptographic box used for decryption.
    - hashes (dict): A dictionary where the {row_id: hash} pairs are stored.

    Returns:
    - None: This function does not return a value. It updates the row and hashes dictionary in place.
    """
    if not row['dpv210'] or not row['rivm_exported_at']:
        # Retrieve columns required for hashing
        hash_row_sql = HashRow.sql_by_id(row['be_row_id'])
        # We need to use a different cursor here because of stuff in create_csv.py
        with connection.cursor() as cursor:
            cursor.execute(hash_row_sql)
            hash_row_sql_result = cursor.fetchall()
            connection.commit()

        # Create row_instance necessary for hashing and insert the hash into the other row object
        postcode_service = Postcode2Service(connection)  # pylint: disable=too-many-function-args
        charge_number_service = ChargeNumberService(connection)
        row_instance = ExportRow(
            box,
            bsn_service,
            charge_number_service,
            postcode_service,
            hash_row_sql_result[0],
            row['date_of_vaccination'],
        )
        csv_row = row_instance.get_csv_row(dpv210=False)
        csvfile = io.StringIO()
        wrapper = Writer(
            csvfile.write,
            lambda csv_row_str: set_hash(
                csv_row_str, row['be_row_id'], hashes
            ),  # pylint: disable=undefined-loop-variable
        )
        csvwriter = csv.writer(wrapper, delimiter=';')
        csvwriter.writerow(csv_row)
        row['export_row_sha256'] = hashes[row['be_row_id']]


def enrich_row(row, decrypted_dossiers, box, connection, hashes, bsn_service):  # pylint: disable=too-many-arguments
    """
    Enriches a single row of vaccination data with decrypted details and additional notes.

    Decrypts the payload of vaccination data using the given `box` (encryption box), which contains the keys,
    and merges notes from the `decrypted_dossiers` if they exist for the corresponding dossier.
    The function also standardizes and infers certain data points like consent and selection criterion.
    Finally, it calls `enrich_hash` to further enrich the row with hash-related information.

    Parameters:
    - row (dict): The row of vaccination data to be enriched. Must contain 'payload' with encrypted content.
    - decrypted_dossiers (dict): A dictionary of decrypted dossiers indexed by BSN (Dutch citizen service number).
    - box (nacl.secret.SecretBox): The encryption box used for decrypting the payload.
    - connection: The database connection object (the type depends on the database being used).
    - hashes (dict): A dictionary for storing and accessing various hashes used in the system.
    - bsn_service: BSN Service.

    Returns:
    - None: The function modifies the `row` dictionary in place and does not return a value.

    Raises:
    - nacl.exceptions.CryptoError: If the decryption process fails.
    - KeyError: If required keys are missing in the `row` dictionary.
    - ValueError: If JSON decoding fails or if there are issues with data type conversions.
    """
    # Decrypt payload of vaccinations and retrieve relevant note from decrypted dossiers if applicable
    payload = row['payload']
    nonce = nacl.encoding.Base64Encoder.decode(payload['nonce'])
    decrypted_json = box.decrypt(payload['ctext'], nonce, encoder=Base64Encoder).decode()
    decrypted = json.loads(decrypted_json)
    decrypted['bsn'] = decrypted['bsn'].zfill(9)
    dossier_bsn = compute_identity_hash(
        patient_bsn=decrypted['bsn'], date_of_birth=decrypted['date_of_birth'], surname=decrypted['surname']
    )
    for key, value in decrypted.items():
        row[key] = value

    # Everything is decrypted successfully but all vaccinations on acceptance have note='' so be aware this makes
    # verifying more difficult!
    # vaccination.note should be merged with dossier.note but is not always filled in
    # (vaccination.note is an encrypted field in the vaccination.payload blob)
    note = decrypted_dossiers.get(dossier_bsn, {}).get('note')
    if note:
        if row['note']:
            row['note'] += "\n"
        row['note'] = note

    # If data is missing, assume no consent was given to share data with either RIVM or
    # General Practicioner
    if 'rivm_opt_in' not in row or not row['rivm_opt_in']:
        row['rivm_opt_in'] = 'False'

    # Fix selection criterion
    if 'selection_criterion' not in row or not row['selection_criterion']:
        row['selection_criterion'] = 'Nonspecific'
    elif row['selection_criterion'] == 1:
        row['selection_criterion'] = 'Medical'
    elif row['selection_criterion'] == 2:
        row['selection_criterion'] = 'Occupational'
    elif ['selection_criterion'] == 3:
        row['selection_criterion'] = 'Age'

    enrich_hash(row, connection, box, hashes, bsn_service)

    if row['zkvi_version'] == '2.11.1':
        enrich_from_brp(row, bsn_service)

    # Not all vaccinations have the same fields in the encrypted blob. So for all fields that are in the
    # decrypt_fields but not in the decrypted blob, set a default
    for field in DECRYPTED_FIELDS:
        if field not in row:
            row[field] = ''


def check_path(path):
    """
    Verifies the specified path, ensuring it is a directory and is empty. If the path does not exist, it attempts to
    create it.

    This function checks the following conditions in order:
    - If the path exists and is not a directory, it prints an error message and exits the script.
    - If the path exists as a directory but is not empty, it prints an error message and exits the script.
    - If the path does not exist, it attempts to create the directory.

    If the directory creation fails due to exceptions like FileExistsError, PermissionError, or OSError,
    it prints the respective error message and exits the script.

    Parameters:
    - path (str): The file system path that needs to be checked and potentially created.

    Returns:
    - None: The function either succeeds in verifying an empty directory path, creates directory, or exits the script.

    Side Effects:
    - May print to stdout :-)
    - May create a directory at the specified path <3
    - Exits the script with status code 1 on encountering any issues :-O

    Raises:
    - SystemExit: The function will exit the app with a status code of 1 if any checks fail or directory creation fails.
    """
    if os.path.exists(path):
        if not os.path.isdir(path):
            print(f"The path {path} exists but is not a directory. Please provide a directory path.")
            sys.exit(1)
        if os.listdir(path):
            print(f"The path {path} exists but is not empty!")
            sys.exit(1)
    else:
        try:
            os.makedirs(path)
            print(f"The directory {path} has been created.")
        except [FileExistsError, PermissionError, OSError] as mkdir_exception:
            print(f"An error occurred while trying to create the directory: {mkdir_exception}")
            sys.exit(1)


def generate_csv_row(row, hpk_code_obj):
    """
    Constructs a dictionary object representing a row for CSV export.

    The function takes in data from a row retrieved from the database and an object containing the HPK code
    corresponding to the lot number of the vaccination. It formats these into a dictionary that aligns with the
    expected CSV columns.

    Args:
    - row (dict): A dictionary containing the data for a single row from the database query result.
    - hpk_code_obj (dict): A dictionary containing the 'hpk_code' which is associated with the 'lot_number' from the row.

    Returns:
    - dict: A dictionary with keys corresponding to the CSV column names and values formatted for export.
    """
    return {
        'agb_code': row['agb_code'],
        'agb_name': row['agb_name'],
        'note': row['note'],
        'rivm_exported_at': row['rivm_exported_at'],
        'bsn': row['bsn'],
        'firstname': row['firstname'],
        'infix': row['infix'],
        'surname': row['surname'],
        'date_of_birth': row['date_of_birth'],
        'date_of_vaccination': row['date_of_vaccination'],
        'lot_number': row['lot_number'],
        'hpk_code': hpk_code_obj['hpk_code'],
        'vaccination_number': row['vaccination_number'],
        'location': row['location'],
        'vaccine_name': row['vaccine_name'],
        'selection_criterion': row['selection_criterion'],
        'registrant': row['registrant'],
        'export_row_sha256': row['export_row_sha256'],
        'rivm_opt_in': row['rivm_opt_in'],
        'be_creation': row['be_creation'],
        'zkvi_version': row['zkvi_version'],
        'be_row_id': row['be_row_id'],
    }


def get_crypto_boxes():
    """
    Initializes and returns cryptographic box objects for encryption and decryption.

    This function retrieves the necessary keys from the HSM (Hardware Security Module) and
    constructs two NaCl cryptographic box objects: one for secret key encryption/decryption
    and one for public key encryption/decryption.

    Returns:
        tuple: A tuple containing two NaCl box objects.
            - The first box object is a SecretBox for symmetric key encryption/decryption.
            - The second box object is a SealedBox for asymmetric encryption/decryption.

    Raises:
        Exception: If there's an issue in retrieving the keys from the HSM or initializing the box objects.
    """
    retrieve_hsm = RetrieveHSMKey()
    _, raw_key = retrieve_hsm.rawkey_from_file('encrypt_key_file')
    _, dossier_raw_key = retrieve_hsm.rawkey_from_file('dossier_db_key_priv')
    box = nacl.secret.SecretBox(raw_key.encode(), encoder=Base64Encoder)
    dossier_box = nacl.public.SealedBox(PrivateKey(dossier_raw_key, encoder=Base64Encoder))
    return box, dossier_box


def decrypt_dossier_notes(real_dict_cursor, dossier_box):
    """
    Decrypts notes from dossiers and maps them to their respective BSNs.

    Args:
    - real_dict_cursor: Database cursor to execute the fetch query.
    - dossier_box: SealedBox object for decryption.

    Returns:
    - dict: A dictionary with BSNs as keys and decrypted notes as values.
    """
    real_dict_cursor.execute('SELECT note, bsn_external FROM dossiers;')
    dossiers = real_dict_cursor.fetchall()
    decrypted_dossiers = {}
    for dossier in dossiers:
        decrypted_note = dossier_box.decrypt(dossier['note'], encoder=Base64Encoder).decode()
        decrypted_dossiers[dossier['bsn_external']] = {'note': decrypted_note}
    return decrypted_dossiers


def main():  # pylint: disable=too-many-locals disable=too-many-statements
    """
    Main execution function for vaccine data export.

    Processes command-line arguments, establishes a database connection, and
    decrypts dossiers. It fetches batches of vaccine records, enriches them,
    and writes them to CSV files, handling most errors encountered.
    """
    parser = argparse.ArgumentParser(prog='zkvi_export')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='./harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument('-p', '--path', help='Path to backup to', default='./tools/zkvi-export-files/')
    args = parser.parse_args()
    check_path(args.path)
    config.read_file(args.config)
    connection = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})
    real_dict_cursor = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    box, dossier_box = get_crypto_boxes()
    decrypted_dossiers = decrypt_dossier_notes(real_dict_cursor, dossier_box)
    hpk_codes = requests.get('https://hpkcode.nl/').json()['hpk_codes']
    bsn_service = BSNOpvragenService()

    written_vaccinations_amount = 0
    hashes = {}
    offset = 0  # pylint: disable=invalid-name

    real_dict_cursor.execute(SQL_QUERY.format(batch_size=BATCH_SIZE, offset=offset))
    result = real_dict_cursor.fetchall()
    while len(result) != 0:
        print('Exporting new batch of vaccinations.. Size: ', len(result))
        for row in result:
            enrich_row(row, decrypted_dossiers, box, connection, hashes, bsn_service)

            hpk_code_obj = get_hpk_code_obj(row['lot_number'], hpk_codes)
            csv_row_obj = generate_csv_row(row, hpk_code_obj)

            try:
                agb_code = csv_row_obj['agb_code']
                if not agb_code:
                    agb_code = "agb-missing"

                directory_name = args.path + agb_code
                if not os.path.isdir(directory_name):
                    os.mkdir(directory_name)
                file_string = directory_name + '/' + agb_code + '.csv'

                if os.path.isfile(file_string):
                    with open(file_string, "a", newline="") as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=FIELDS, delimiter=';')
                        writer.writerow(csv_row_obj)
                        written_vaccinations_amount += 1
                else:
                    with open(file_string, "w", newline="") as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=FIELDS, delimiter=';')
                        writer.writeheader()
                        writer.writerow(csv_row_obj)
                        written_vaccinations_amount += 1
            except BaseException as error:  # pylint: disable=broad-except
                print(f'Error when exporting vaccination with ID={row["be_row_id"]}')
                print(error)
                raise

        offset += BATCH_SIZE
        real_dict_cursor.execute(SQL_QUERY.format(batch_size=BATCH_SIZE, offset=offset))
        result = real_dict_cursor.fetchall()
        print('Starting new batch')
    connection.close()
    print(f'Done! Exported {written_vaccinations_amount} vaccinations to CSV.')


if __name__ == '__main__':
    main()
