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


class CreateAdminJob(UserJobRow):

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {} WHERE (resolved_at is null and job_type = 'create' and failed = false)".format(  # nosec
            ", ".join(cls.table_columns),
            cls.account_jobs_table
        ))
        return sql

    def write_sql(self):
        keys = list(self.write_columns.keys())
        sql, values = super().write_sql()

        if not self.write_result and self.post_result:
            # Create new administrator in zeiko
            sql = (
                "INSERT INTO public.administrators "  # nosec
                "({}) VALUES ({}) "
                "RETURNING id;".format(
                    ", ".join(keys),
                    ', '.join(['%s'] * len(self.write_columns)))
            )
            encrypted_fields = ["initial_password", "otp_url"]

            key_index = 0
            for key in keys:
                if key in encrypted_fields:
                    values[key_index] = self._encrypt(self.post_result.get(key))
                if key == "created_at":
                    values[key_index] = datetime.now()
                key_index += 1

        else:
            # Update the 'user_id' on the account job
            # Write_result holds the id from the created zeiko admin
            sql = (
                "UPDATE {} "  # nosec
                "SET user_id={}"
                " where id='{}'".format(self.account_jobs_table, self.write_result[0], self.uuid)
            )

        return sql, values

    def validate_sql(self, *args):
        sql = ("SELECT count(*) FROM public.organisations WHERE"
               " (resolved_at is null and id = %s)")
        return sql, [self.row['fields_data']['organisation']]

    def validate(self, result):
        return result[0][0] == 0
