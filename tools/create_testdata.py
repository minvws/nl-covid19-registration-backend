#!/bin/env python3

import argparse
import csv
import io
import re
import random
import time
from datetime import datetime, date
import psycopg2
from app.harrie5.config import config
from app.harrie5.plugins.bsn_test_data import bsn_range

_RE_ONLY_NUMBERS = re.compile(r'\D+')
_DATABASE_DATE_FORMAT = "%Y-%m-%dT%H:%i:%s"
_EXPORT_DATE_FORMAT = "%d-%m-%Y"

class ChargeNumberService:
    table_columns = ["hpk_code", "product_name", "lot_number", "entry_date", "expiration_date", "created_at", "updated_at"]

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
        return "SELECT %s FROM public.vaccine_batches;" % ", ".join(cls.table_columns)

    def to_valid_lot_number(self, lot_number: str) -> str:
        if not lot_number:
            raise ValueError('cannot convert empty batch number to valid batch number')

        lot_number = lot_number.upper()
        lot_number = lot_number.replace(" ", "")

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

def get_random_bsn():
    return bsn_range[random.randint(0, len(bsn_range) - 1)]

def get_random_lot():
    lots = list(charge_number_service.by_lot_number.keys())
    lot = lots[random.randint(0, len(lots) - 1)]
    return (lot, charge_number_service.by_lot_number[lot])

def get_random_date(first, last):
    first = int(time.mktime(first.timetuple()))
    if last > date.today():
        last = date.today()
    last = int(time.mktime(last.timetuple()))
    result = random.randint(first, last)
    return date.fromtimestamp(result)

def get_random_surname():
    name = chr(random.randint(ord("A"), ord("Z")))
    for _ in range(0,random.randint(3,8)):
        name += chr(random.randint(ord("a"), ord("z")))
    return name

def get_random_zorgnummer():
    agb = ""
    for _ in range(0,8):
        agb += str(random.randint(0,9))
    return agb

def get_random_agb():
    agb = ""
    for _ in range(0,8):
        agb += str(random.randint(0,9))
    return agb

def get_random_selection():
    return random.randint(1,3)

def get_random_bescas_location():
    items = ["AR", "BO", "CU", "SA", "SE", "SM"]
    return items[random.randint(0, len(items) - 1)]

def generate_base(include_optional):
    lot_number, lot_details = get_random_lot()

    record = {
        "location": get_random_surname(),
        "date_of_vaccination": get_random_date(lot_details["entry_date"], lot_details["expiration_date"]),
        "lot_number": lot_number,
        "vaccine_name": lot_details["product_name"],
        "vaccination_number": str(random.randint(1,2))
    }

    if include_optional:
        if random.randint(0,1):
            record["agb_code"] = get_random_agb()
        if random.randint(0,1):
            record["applicator"] = "{} {}".format(get_random_surname(), get_random_surname())
        if random.randint(0,1):
            record["applicator_function"] = get_random_surname()
        if random.randint(0,1):
            record["selection_criterion"] = get_random_selection()
        if random.randint(0,1):
            record["note"] = "Lorem ipsum dolor sit amet, consectetur adipiscing elit."
    return record

def generate_bsn(include_optional):
    record = generate_base(include_optional)
    record["type"] = "bsn"
    record["bsn"] = get_random_bsn()
    record["surname"] = "Test_Geslachtsnaam" # resources/test/bsn-opvragen.json
    record["date_of_birth"] = "2000" # resources/test/bsn-opvragen.json
    return record

def generate_zorgnummer(include_optional):
    record = generate_base(include_optional)
    record["type"] = "zorgnummer"
    record["zorgnummer"] = get_random_zorgnummer()
    record["surname"] = get_random_surname()
    record["date_of_birth"] = str(random.randint(1920,2020))
    return record

def generate_no_opt_in(include_optional):
    record = generate_base(include_optional)
    record["type"] = "no-opt-in"
    if include_optional:
        if random.randint(0,1):
            record["surname"] = get_random_surname()
        if random.randint(0,1):
            record["date_of_birth"] = str(random.randint(1920,2020))
    return record

def generate_bescas(include_optional):
    record = generate_base(include_optional)
    record["type"] = "bescas"
    record["location"] = get_random_bescas_location()
    if include_optional:
        if random.randint(0,1):
            record["bsn"] = get_random_zorgnummer()
        if random.randint(0,1):
            record["surname"] = get_random_surname()
        if random.randint(0,1):
            record["date_of_birth"] = str(random.randint(1920,2020))
    return record

def write(record):
    row = []
    for column in columns:
        if column in record:
            row.append(record[column])
        else:
            row.append("")
    csvwriter.writerow(row)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(prog='Create testdata')
    parser.add_argument('-o', '--output',
                        help='File to which the exported data should be written',
                        default=None, type=str, required=False)
    parser.add_argument('-c', '--config',
                        help='Configuration file',
                        default='harrie5.conf', type=argparse.FileType('r'))
    parser.add_argument('-b', '--bsn', help='BSN', default=10, type=int)
    parser.add_argument('-z', '--zorgnummer', help='Zorgnummer', default=10, type=int)
    parser.add_argument('-B', '--bescas', help='Bescas', default=10, type=int)
    parser.add_argument('-n', '--nooptin', help='No-opt-in', default=10, type=int)
    parser.add_argument('-O', '--nooptional', help='Do not populate optional fields (at random)', action='store_true')
    args = parser.parse_args()
    config.read_file(args.config)

    # fmt: off
    # Connect to the database
    conn = psycopg2.connect(**{
        k: v
        for k, v
        in config['database'].items()
        if k not in config.defaults()
    })
    # fmt: on

    charge_number_service = ChargeNumberService(conn)

    columns = [
        "type",
        "bsn",
        "zorgnummer",
        "surname",
        "date_of_birth",
        "date_of_vaccination",
        "lot_number",
        "location",
        "vaccine_name",
        "vaccination_number",
        "agb_code",
        "applicator",
        "applicator_function",
        "selection_criterion",
        "note"
    ]

    csvfile = io.StringIO()
    csvwriter = csv.writer(csvfile, delimiter=',')

    optional = not args.nooptional

    while args.bsn or args.zorgnummer or args.nooptin or args.bescas:
        if args.bsn and random.randint(0,1):
            write(generate_bsn(optional))
            args.bsn -= 1
        if args.zorgnummer and random.randint(0,1):
            write(generate_zorgnummer(optional))
            args.zorgnummer -= 1
        if args.nooptin and random.randint(0,1):
            write(generate_no_opt_in(optional))
            args.nooptin -= 1
        if args.bescas and random.randint(0,1):
            write(generate_bescas(optional))
            args.bescas -= 1


    csvfile.seek(0)
    data = ",".join(columns) + "\n" + "{}\n".join(line.strip() for line in csvfile)

    outputFilename = args.output if args.output else "testdata-{}.csv".format(
        datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo).strftime("%Y%m%d%H%M")
    )

    with open(outputFilename, "w") as output_file:
        output_file.write(data)

    print(outputFilename)
