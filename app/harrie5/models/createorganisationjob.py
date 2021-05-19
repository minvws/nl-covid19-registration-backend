import json
import queue
import logging
from datetime import datetime
from nacl.encoding import Base64Encoder
import nacl.secret
import nacl.utils
import nacl.hash
from .databaserowwithencryptedpayload import DatabaseRowWithEncryptedPayload
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from .databaselogentry import DatabaseLogEntry
from .databasecollection import DatabaseCollection
from app.harrie5.utils import jsonexport
from app.harrie5.config import config
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from .databaserow import DatabaseRow
from app.harrie5.services.hsm import RetrieveHSMKey
from .userjobrow import UserJobRow


class CreateOrganisationJob(UserJobRow):
    _config_section = "Organisations"
    post_endpoint = config[_config_section]['api_post_create_organisation']

    table_columns = [
        "id",
        "label",
        "agb_code",
        "resolved_at"
    ]

    def as_json(self, *args):
        return jsonexport.dumps({
            "id": self.get("uuid"),
            "label": self.get("label"),
            "agb_code": self.get("agb_code")
        })

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {} WHERE (resolved_at is null)".format( # nosec
            ", ".join(cls.table_columns),
            "public.organisations"
        ))
        return sql

    def find_sql(self):
        sql = "SELECT id FROM public.organisations WHERE id = '{}'".format(self.uuid) # nosec
        return sql, ()

    def update_sql(self, record_id):
        return (
            "UPDATE public.organisations " # nosec
            "SET resolved_at = '{0}' "
            "where id='{1}'".format(
                datetime.now(),
                record_id
                )
            ), []
