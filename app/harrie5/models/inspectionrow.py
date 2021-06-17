import queue
import logging
from .databaserowwithencryptedpayload import DatabaseRowWithEncryptedPayload

class InspectionRow(DatabaseRowWithEncryptedPayload):
    _config_section = "Inspections"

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
        "version",
        "validated"
    ]

    encrypted_fields = [
        'bsn',
        'zorgnummer',
        'date_of_vaccination',
        'date_of_birth',
        'note',
        'surname',
        'location',
        'registrant',
        'datetime'
    ]

    skip_export = [
        'payload',
        'external_id',
        'id'
    ]

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        self.request_uuid = kwargs["request_uuid"] if "request_uuid" in kwargs else None

    @classmethod
    def sql(cls, filters):
        sql_base = "SELECT {} FROM public.vaccinations".format(', '.join(cls.table_columns)) # nosec

        wheres = []
        values = []
        for key in filters:
            wheres.append("{} = %s ".format(key))
            values.append(filters[key])

        return (sql_base + (' {}{} ORDER BY id ASC;'.format("WHERE " if wheres else "", " AND ".join(wheres))), values)

    def filter(self, filters):
        if not filters:
            filters = self.collection.filters

        for key in filters:
            # Filter has to match with all arguments given
            if self.__getattr__(key) != filters[key]:
                return False

        return True

    def as_dict(self):
        data = super().as_dict()
        encrypted_fields = self.__class__.encrypted_fields
        for encrypted_field in encrypted_fields:
            try:
                data[encrypted_field] = getattr(self, encrypted_field)
            except AttributeError:
                logging.warning("Missing %s on vaccination object", encrypted_field)
                continue

        return data
