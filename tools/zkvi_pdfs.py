"""
PDF Generation and HL7FHIR Metadata Attachment Module

This module is designed to automate the generation of PDF reports, JSON, and XML files
from CSV data input. It reads from specified directories containing CSV files with
vaccination data, processes the data to generate structured JSON and XML, and finally
creates PDF reports with attached metadata files. The module also attaches these JSON
and XML files as metadata to the corresponding PDF reports.

Features:
- Locate CSV files within given directories.
- Parse vaccination data and generate JSON and XML representations.
- Create PDF reports with custom styling and page breaks for each entry.
- Attach JSON and XML metadata to the corresponding PDFs.

Dependencies:
- requests: For making HTTP requests to retrieve data.
- dict2xml: For converting dictionary data to XML format.
- reportlab: For generating PDF files and defining their styles.
- pikepdf: For PDF manipulation, specifically attaching files to PDFs.

Usage:
The script is intended to be run as a command line tool. It requires one or more target
directories to be specified which contain the CSV files to be processed.

    python -m tools.zkvi_pdfs target_directory1 [target_directory2 ...]

The script fetches HPK (Healthcare Product Code) data via an HTTP request and uses that
to associate each vaccination event with the correct product information.

Notes:
- This script assumes the existence of certain keys in the CSV data (like 'bsn' and 'lot_number').
- Fonts required for the PDF generation should be present in the specified path.
- The dict2xml library usage requires manual insertion of root element tags in the XML output.
"""

import csv
import json
import os
import argparse
from pathlib import Path
from collections import defaultdict
import requests
import dict2xml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pikepdf import Pdf, AttachedFileSpec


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


def find_csv_file(directory):
    """
    Find the first .csv file in the specified directory.

    Parameters:
    - directory (str): The directory to search for .csv files.

    Returns:
    - str: The filename of the first .csv file if found; otherwise, None.
    """
    for file in os.listdir(directory):
        if file.endswith('.csv'):
            return file
    print(f"No CSV found in {directory}")
    return None


def generate_json_file(directory, bsn, data):
    """
    Generate a HL7FHIR JSON file from the given data.

    Parameters:
    - directory (str): The directory where the JSON file will be saved.
    - bsn (str): The base filename to be used as a unique identifier.
    - data (dict): The data to be saved in JSON format.
    """
    file_name = f"{directory}/{bsn}.json"
    with open(file_name, 'w', encoding='utf-8') as json_file:
        json.dump(data, json_file, ensure_ascii=False, indent=4)


def generate_xml_file(directory, bsn, data):
    """
    Generate an HL7FHIR XML file from the given data.

    Parameters:
    - directory (str): The directory where the XML file will be saved.
    - bsn (str): The base filename to be used as a unique identifier.
    - data (dict): The data that will be converted to XML format.
    """
    xml_path = f"{directory}/{bsn}"
    xml_file_path = f"{xml_path}.xml"
    with open(xml_file_path, 'w', encoding='utf-8') as xml_file:
        xml_file.write(dict2xml.dict2xml(data, xml_path))

    # Because the dict2xml library doesn't allow for root object naming, so we need to do this to have
    # the correct root element.
    with open(xml_file_path, mode='r') as written_xml_file:
        lines = written_xml_file.readlines()  # Read all lines into a list

    if lines:
        opening = lines[0].strip()
        closing = lines[-1]
        with open(xml_file_path, mode='r') as written_xml_file:
            rewritten_xml = written_xml_file.read().replace(opening, '<Immunization xmlns="http://hl7.org/fhir">')
            rewritten_xml = rewritten_xml.replace(closing, '</Immunization>')
        with open(xml_file_path, mode='w') as old_xml_file:
            old_xml_file.write(rewritten_xml)


def generate_pdf_file(directory, bsn, rows, table_style):
    """
    Generate a PDF file containing tables for each row of data provided.

    Parameters:
    - directory (str): The directory to save the generated PDF file.
    - bsn (str): The base filename to be used as a unique identifier.
    - rows (list): A list of row data to be included in the PDF as tables.
    - table_style (TableStyle): The style configuration for the tables.
    """
    pdf_file_path = f'{directory}/{bsn}.pdf'
    pdf_file = SimpleDocTemplate(pdf_file_path, pagesize=A4)
    tables = []
    for row in rows:
        data = create_data_row(row)
        tables.append(Table(data=data, style=table_style))
        if row != rows[-1]:
            tables.append(PageBreak())
    pdf_file.build(tables)


def attach_metadata_to_pdfs(target_dirs):
    """
    Attach metadata in the form of JSON and XML files to PDF files in the given directories.

    Parameters:
    - target_dirs (list): A list of directories that contain PDF files to which metadata will be attached.
    """
    for exported_csv_dir in target_dirs:
        print(f'Processing directory for PDF metadata attachment: {exported_csv_dir}')
        for file in os.listdir(exported_csv_dir):
            if file.endswith('.pdf'):
                pdf = Pdf.open(exported_csv_dir + '/' + file, allow_overwriting_input=True)
                json_file = AttachedFileSpec.from_filepath(pdf, Path(f'{exported_csv_dir}/{file[:-4]}.json'))
                xml_file = AttachedFileSpec.from_filepath(pdf, Path(f'{exported_csv_dir}/{file[:-4]}.xml'))
                pdf.attachments[f'{file[:-4]}.json'] = json_file
                pdf.attachments[f'{file[:-4]}.xml'] = xml_file
                pdf.save()


def create_data_row(row):
    """
    Create a data row suitable for inclusion in a report table from a dictionary of key-value pairs.

    Parameters:
    - row (dict): The dictionary containing the data.

    Returns:
    - list: A formatted list suitable for a report table, with a header row followed by data rows.
    """
    return [['Key', 'Value']] + [[key, value] for key, value in row.items()]


def create_json_data(row, hpk_codes):
    """
    Create a JSON structure for an HL7FHIR immunization record based on a row of data and HPK codes.

    Parameters:
    - row (dict): A dictionary containing the data for a single immunization record.
    - hpk_codes (list): A list of HPK code objects to retrieve related information.

    Returns:
    - dict: A dictionary structured as per FHIR standards for immunization records.
    """
    export_row_sha256 = row['export_row_sha256']
    hpk_code_obj = get_hpk_code_obj(row['lot_number'], hpk_codes)
    return {
        "resourceType": "Immunization",
        "id": export_row_sha256,
        "contained": [
            {
                "resourceType": "Medication",
                "id": hpk_code_obj["hpk_code"],
                "meta": {"profile": ["https://fhir.devdays.com/R4/StructureDefinition/ImmunizationProfile"]},
                "identifier": [{"system": "https://hpkcode.nl/"}],
                "code": {
                    "coding": [
                        {"system": "http://snomed.info/sct", "code": hpk_code_obj["vp"]},
                        {
                            "system": "https://ec.europa.eu/health/documents/community-register/html/reg_hum_act.htm",
                            "code": hpk_code_obj["mp"],
                        },
                    ]
                },
                "batch": {
                    "lotNumber": row['lot_number'],
                    "expirationDate": hpk_code_obj["expiration_date"],
                },
            },
            {
                "resourceType": "Encounter",
                "id": "prik-moment",
                "status": "finished",
                "class": {"code": "AMB"},
                "subject": {"identifier": {"system": "http://fhir.nl/fhir/NamingSystem/bsn", "value": row["bsn"]}},
                "location": [{"location": {"reference": "#ziekenhuis"}}],
            },
            {
                "resourceType": "Location",
                "id": "ziekenhuis",
                "type": [
                    {"coding": [{"system": "https://www.vektis.nl/agb-register/zoeken", "code": row["agb_code"]}]}
                ],
            },
        ],
        "patient": {"identifier": {"system": "http://fhir.nl/fhir/NamingSystem/bsn", "value": row["bsn"]}},
        "occurrenceDateTime": row["date_of_vaccination"],
        "doseQuantity": {"value": 1},
        "protocolApplied": [{"doseNumber": row["vaccination_number"], "seriesDose": hpk_code_obj["total_doses"]}],
        "performer": [{"actor": {"display": row["registrant"]}}],
    }


def generate_files(target_dirs, hpk_codes, list_style):
    """
    Generate JSON, XML, and PDF files for the data found in CSV files within the given directories.

    Parameters:
    - target_dirs (list): Directories to search for CSV files and to save the generated files.
    - hpk_codes (list): A list of HPK codes to be used for creating JSON data.
    - list_style (TableStyle): The style configuration for the tables to be included in the PDFs.
    """
    for exported_csv_dir in target_dirs:
        print(f'Generating files in: {exported_csv_dir}')
        combined_values = defaultdict(list)
        with open(exported_csv_dir + '/' + find_csv_file(exported_csv_dir), 'r') as csv_file:
            reader = csv.DictReader(csv_file, delimiter=';')
            for row in reader:
                bsn = row['bsn']
                if not bsn:
                    bsn = "bsn-missing"
                    row['bsn'] = bsn

                row_copy = dict(row)
                combined_values[bsn].append(row_copy)

        for bsn, rows in combined_values.items():
            json_data = []
            for row in rows:
                if len(rows) == 1:
                    json_data = create_json_data(row, hpk_codes)
                else:
                    json_data.append(create_json_data(row, hpk_codes))

            generate_json_file(exported_csv_dir, bsn, json_data)
            generate_xml_file(exported_csv_dir, bsn, json_data)
            generate_pdf_file(exported_csv_dir, bsn, rows, list_style)


def main():
    """
    Main function to parse command-line arguments and generate files.

    Expects one or more directory paths to process. Retrieves HPK codes from a remote resource,
    registers a custom font for PDF generation, and defines the table style for PDFs.

    After processing the directories, attaches metadata to the generated PDFs.
    """
    parser = argparse.ArgumentParser(description="Create PDFs in given directories.")
    parser.add_argument('target_dirs', nargs='+', help='One or more directories to create PDFs for.')
    args = parser.parse_args()
    target_dirs = sorted(set(args.target_dirs))

    hpk_codes = requests.get('https://hpkcode.nl/').json()['hpk_codes']

    pdfmetrics.registerFont(TTFont('Roboto', 'fonts/Roboto-Regular.ttf'))
    list_style = TableStyle(
        [
            ('LINEABOVE', (0, 1), (-1, 1), 2, colors.green),
            ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.black),
            ('BOX', (0, 0), (-1, -1), 0.25, colors.black),
            ('FONTNAME', (0, 0), (-1, -1), 'Roboto'),
        ]
    )

    generate_files(target_dirs, hpk_codes, list_style)
    attach_metadata_to_pdfs(target_dirs)


if __name__ == "__main__":
    main()
