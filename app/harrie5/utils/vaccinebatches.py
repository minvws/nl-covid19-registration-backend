#!/bin/env python3

from datetime import date
import logging
import psycopg2
import app.harrie5.modules #pylint: disable=unused-import # noqa: F401 Need to import modules because of circular dependencies
from app.harrie5.config import config


class ChargeNumberService:
    table_columns = ["hpk_code", "product_name", "lot_number", "entry_date", "expiration_date",
                     "created_at", "updated_at"]

    def __init__(self):
        # fmt: off
        self.conn = psycopg2.connect(**{
            k: v
            for k, v
            in config['database'].items()
            if k not in config.defaults()
        })
        # fmt: on
        self.charge_numbers = []
        self.by_lot_number = {}
        self.first_delivery = {}
        self.initialize()

    @classmethod
    def sql(cls):
        return ("SELECT " + (", ".join(cls.table_columns)) +  # nosec
                " FROM public.vaccine_batches;")
        # (This is secure because table_columns is a constant and not user input)

    def initialize(self):
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(self.sql())
                for row_data in cursor.fetchall():
                    row = dict(zip(self.table_columns, row_data))
                    self.charge_numbers.append(row)
            self.conn.commit()
        except Exception as error:
            self.conn.rollback()
            raise Exception('ERROR: Failed to read vaccine batches') from error

        self.by_lot_number = {row['lot_number']: row for row in self.charge_numbers}
        self.first_delivery = {
            row['lot_number']: row['entry_date']
            for row in self.charge_numbers
        }

    def to_valid_lot_number(self, lot_number: str, case_insensitive: bool = False, attempts: int = 0) -> str:
        if not lot_number:
            raise ValueError('cannot convert empty batch number to valid batch number')

        if case_insensitive:
            lot_number = lot_number.upper()
        lot_number = lot_number.replace(" ", "")
        lot_number = lot_number.replace("EMO0", "EM0")
        lot_number = lot_number.replace("EMO", "EM0")

        valid_alternatives = []
        for charge_number in self.charge_numbers:
            if charge_number['lot_number'] == lot_number:
                return lot_number

            # catch cases where people have entered '6795' --> EJ6795
            # 6795... moderna 300046795 --> 300046795
            if charge_number['lot_number'].find(lot_number) >= 0:
                valid_alternatives.append(charge_number['lot_number'])

            # 'Pfizer-BioNTech EJ6795'  --> EJ6795
            elif lot_number.find(charge_number['lot_number']) >= 0:
                valid_alternatives.append(charge_number['lot_number'])

        if not valid_alternatives and attempts >= 2:
            raise ValueError('could not recuperate batch number ("{}")'.format(lot_number))

        if not valid_alternatives:
            self.initialize()
            attempts += 1
            return self.to_valid_lot_number(lot_number, case_insensitive, attempts)

        if len(valid_alternatives) == 1:
            return valid_alternatives[0]

        logging.warning('found %d valid alternatives for batch number %s', len(valid_alternatives), lot_number)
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
