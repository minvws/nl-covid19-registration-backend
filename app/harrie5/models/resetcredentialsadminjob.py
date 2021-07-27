import queue
import logging
from datetime import datetime
from .userjobrow import UserJobRow
from app.harrie5.config import config
from app.harrie5.utils import jsonexport


class ResetCredentialsAdminJob(UserJobRow):

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)

        self.write_columns = {
            "initial_password": "initial_password",
            "otp_url": "otp_url"
        }

        # Post request (ApiJsonPost)
        self.post_endpoint = config[self._config_section]['api_post_reset_user']

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {} WHERE (resolved_at is null and job_type = 'reset_credentials' and failed = false)".format( # nosec
            ", ".join(cls.table_columns),
            "public.account_jobs"
        ))
        return sql

    def as_json(self, *args):
        return jsonexport.dumps({
            "user_email": self.get_field("email")
        })

    def write_sql(self):
        logging.debug("Resetting credentials for administrator")
        keys = list(self.write_columns.keys())
        sql, values = super().write_sql()
        if not self.write_result and self.post_result:
            # Create new administrator in zeiko
            encrypted_fields = ["initial_password", "otp_url"]
            sql = (
                "UPDATE public.administrators " # nosec
                "SET {} = %s, updated_at='{}' WHERE id = %s".format(" = %s, ".join(keys), datetime.now())
            )

            key_index = 0
            for key in keys:
                if key in encrypted_fields:
                    values[key_index] = self._encrypt(self.post_result.get(key))
                if key == "created_at":
                    values[key_index] = datetime.now()
                key_index += 1

        values.append(self.get("user_id"))
        return sql, values
