from datetime import datetime
import json

import queue

from .message import Message
from .databaserow import DatabaseRow


class Vaccination(Message):
    _config_section = "Vaccination"

    def query_log_error(self):
        query = (
            'INSERT INTO failed_registrations'
            '(external_id, failed_at, source, error, exception, payload)'
            'VALUES (%s, %s, %s, %s, %s, %s)'
        )
        values = [
            self.uuid,
            datetime.now(),
            self.stage,
            self.error,
            self.exception,
            json.dumps(self.payload),
        ]
        return query, values


class VaccinationRow(DatabaseRow):

    skip_export = []

    table = "vaccinations"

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
        "additional_vaccination",
        "booster",
        "vaccination_number",
        "second_vaccination",
        "gender",
        "vaccination_location_postal_code_digits",
        "payload",
        "orig_message",
        "created_at",
        "updated_at",
        "city",
        "region",
        "digest",
        "type_of_identification",
        "validated",
        "version",
    ]

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {}".format(", ".join(cls.table_columns), cls.table), [])  # nosec
        return sql


class VaccinationNotExportedRow(VaccinationRow):
    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)

    @classmethod
    def sql(cls, *args):
        sql = (
            'select {} from {} vaccination left join exported export '  # nosec
            'on export.vaccinations_id = vaccination.id where '
            'export.vaccinations_id is null'.format(
                ", ".join(["vaccination." + column for column in cls.table_columns]), cls.table
            ),
            [],
        )
        return sql
