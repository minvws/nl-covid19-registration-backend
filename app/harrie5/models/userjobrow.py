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


class UserJobRow(DatabaseRow, ApiJsonPost):
    _config_section = "AdminRegistration"

    # Table of the account jobs
    account_jobs_table = "public.account_jobs"

    # Columns from account job
    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
        "failed",
    ]

    # Which field to use as it's id
    uuid_field = "id"

    # writing administrators
    # Key is column name, value is field name
    write_columns = { 
        "name": "name",
        "email": "email",
        "initial_password": "initial_password",
        "otp_url": "otp_url",
        "phone": "phone",
        "location": "location",
        "street_address": "street_address",
        "zipcode": "zipcode",
        "city": "city",
        "country": "country",
        "organisation": "organisation",
        "updated_at": "updated_at",
        "created_at": "created_at",
        "is_admin": "is_admin",
        "is_auditor": "is_auditor",
        "user_function": "user_function",
    }

    # finding account jobs
    # Key is column name, value is field name
    find_columns = {
        "id": "id"
    }

    # If the user_id is outdated on this job
    requires_user_id_update = False

    # Result after writing a new entry in the database
    write_result = []

    # Result after doing a post request to Harrie-4
    post_result = None

    # Post request (ApiJsonPost)
    post_endpoint = config[_config_section]['api_post_create_user']

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)

    def __cmp__(self, other):
        return other.uuid == self.uuid

    def __getattr__(self, name: str) -> object:
        if name in ["initial_password", "otp_url"]:
            return self.get_field(name)
        return super().__getattr__(name)

    def get(self, key):
        return super().__getattr__(key)

    def get_field(self, key):
        return self.get("fields_data").get(key)

    def as_json(self, *args):
        data = {
            "name": self.get_field("name"),
            "email": self.get_field("email"),
            "is_admin": self.get_field("is_admin") or False,
            "is_auditor": self.get_field("is_auditor") or False,
        }
        organisation = self.get_field("organisation")
        if organisation:
            data["organisation"] = organisation

        return jsonexport.dumps(data)

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {} WHERE (resolved_at is null)".format( # nosec
            ", ".join(cls.table_columns),
            cls.account_jobs_table
        ))
        return sql

    @staticmethod
    def _encrypt(value):
        keyid, key = RetrieveHSMKey().retrieve_rawkey(filename='encrypt_key_file')
        box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        ctext = box.encrypt(value.encode(), nonce, encoder=Base64Encoder)
        nonce = ctext.nonce.decode()
        ctext = ctext.ciphertext.decode()
        return json.dumps({'nonce': nonce, 'ctext': ctext, 'keyid': keyid})

    def find_sql(self):
        sql = "SELECT id FROM account_jobs WHERE id = '{}'".format(self.uuid) # nosec
        return sql, ()

    def update_sql(self, record_id):
        return (
            "UPDATE {0} " # nosec
            "SET resolved_at = '{1}', "
            "updated_at = '{1}' "
            "where id='{2}'".format(
                self.account_jobs_table,
                datetime.now(),
                record_id
                )
            ), []

    def write_sql(self):
        sql = ""
        values = []
        for key in self.write_columns:
            values.append(self.get_field(self.write_columns[key]))

        return sql, values

    def query_log_error(self):
        frontend_db_error = None
        backend_db_error = None
        if self.write_result:
            backend_db_error = "Exception writing to database"
        elif self.post_result:
            frontend_db_error = str(self.post_result)

        error_response = {
            "frontend_db": frontend_db_error,
            "backend_db": backend_db_error
        }
        return (
            "UPDATE {0} " # nosec
            "SET resolved_at = '{2}', "
            "failed = True, "
            "response_data = '{1}', "
            "updated_at = '{2}' "
            "where id='{3}'".format(
                self.account_jobs_table,
                json.dumps(error_response),
                datetime.now(),
                self.uuid
                )
            ), []
