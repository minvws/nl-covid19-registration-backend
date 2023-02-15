#!/bin/env python3

import random
import psycopg2
import app.harrie5.modules  # pylint: disable=unused-import # noqa: F401 Need to import modules because of circular dependencies
from app.harrie5.config import config


class Postcode2Service:
    table_columns = ["location", "postal_code_digits"]

    def __init__(self):
        # fmt: off
        self.conn = psycopg2.connect(**{
            k: v
            for k, v
            in config['database'].items()
            if k not in config.defaults()
        })
        # fmt: on
        self.locations = {}

        # Load translation table
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(self.sql())
                for row_data in cursor.fetchall():
                    row = dict(zip(self.table_columns, row_data))
                    location = row[self.table_columns[0]].lower()
                    postcode = row[self.table_columns[1]]
                    if not location in self.locations:
                        self.locations[location] = []
                    self.locations[location].append(postcode)
            self.conn.commit()
        except psycopg2.Error as error:
            self.conn.rollback()
            raise RuntimeError(
                "ERROR: Failed to query postcode2 locations: {}".format(error.diag.message_primary)
            ) from error
        except Exception as error:
            self.conn.rollback()
            raise Exception('ERROR: Failed to query postcode 2 locations: {}'.format(error)) from error

    @classmethod
    def sql(cls):
        return "SELECT %s FROM public.locations;" % ", ".join(cls.table_columns)  # nosec

    def location_to_postcode2(self, location: str) -> str:
        # TODO: Implement fuzzy matching.
        accepted_location = location.lower()
        if accepted_location in self.locations:
            postcodes = self.locations[accepted_location]
            return postcodes[0] if len(postcodes) == 1 else postcodes[random.randint(0, len(postcodes) - 1)]  # nosec
        raise ValueError("unknown location " + location)
