import queue
import logging
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
from .databaserowwithencryptedpayload import DatabaseRowWithEncryptedPayload
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from .databaselogentry import DatabaseLogEntry
from .databasecollection import DatabaseCollection
from app.harrie5.config import config
from app.harrie5.utils import jsonexport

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
        "validated",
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

    @classmethod
    def validate_filters(cls, filters):
        sql_filters = {}
        enc_filters = {}
        for key in filters.keys():
            if (not key in cls.encrypted_fields) and (not key in cls.table_columns) and (not key == "vaccination_range"):
                raise Exception("Invalid filter column in request ({})".format(key))
            if key in cls.encrypted_fields:
                enc_filters[key] = filters[key]
            else:
                sql_filters[key] = filters[key]
        return sql_filters, enc_filters

    @classmethod
    def sql(cls, filters):
        sql_base = "SELECT {} FROM public.vaccinations".format(', '.join(cls.table_columns)) # nosec
        for key in filters.keys():
            if (not key in cls.table_columns) and (not key == "vaccination_range"):
                raise Exception("Invalid (sql) filter column in request ({})".format(key))
        wheres = []
        values = []
        for item in filters:
            if item == 'vaccination_range':
                # special case
                vaccination_range = "((first_vaccination >= %s AND first_vaccination <= %s)"
                vaccination_range += " OR "
                vaccination_range += "(second_vaccination >= %s AND second_vaccination <= %s))"
                wheres += [vaccination_range]
                values += [filters[item][0], filters[item][1], filters[item][0], filters[item][1]]
            elif isinstance(filters[item], list):
                # list
                wheres += ["{} ".format(item) + "in %s"]
                values += [tuple(filters[item])]
            elif filters[item]:
                # value
                wheres += ["{} ".format(item) + "=%s"]
                values += [filters[item]]
            else:
                # NULL
                wheres += ["{} ".format(item) + "is null"]
        return (sql_base + (' {}{} ORDER BY id ASC;'.format("WHERE " if wheres else "", " AND ".join(wheres))), values)

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        self.request_uuid = kwargs["request_uuid"] if "request_uuid" in kwargs else None

    passes_filter = None

    def _filter(self, enc_filters):
        for key in enc_filters:
            if not key in self.__class__.encrypted_fields:
                raise Exception("Invalid (enc) filter column in request ({})".format(key))
            if isinstance(enc_filters[key], list):
                if not self.__getattr__(key) in enc_filters[key]:
                    return False
            elif not self.__getattr__(key) == enc_filters[key]:
                return False
        return True

    def filter(self, enc_filters = None):
        # Returns true when the row passes the filter
        if (not enc_filters) and self.collection:
            enc_filters = self.collection.enc_filters
        self.passes_filter = self._filter(enc_filters)
        return self.passes_filter

    def as_dict(self, export_private = False):
        data = {}
        table_columns = self.__class__.table_columns
        skip_export = self.__class__.skip_export
        encrypted_fields = self.__class__.encrypted_fields
        for key in table_columns:
            if not key in skip_export:
                data[key] = self.__getattr__(key)
        if export_private:
            for key in encrypted_fields:
                if not key in skip_export:
                    data[key] = self.__getattr__(key)
        return data

