import queue
import logging
from datetime import datetime
from .userjobrow import UserJobRow
from app.harrie5.config import config
from app.harrie5.utils import jsonexport


class DeactivateAdminJob(UserJobRow):

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        
        self.post_endpoint = config[self._config_section]['api_post_deactivate_user']

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {} WHERE (resolved_at is null and job_type = 'deactivate' and failed = false)".format( # nosec
            ", ".join(cls.table_columns),
            "public.account_jobs"
        ))
        return sql

    def as_json(self):
        return jsonexport.dumps({
            "user_email": self.get("email")
        })

    def write_sql(self):
        logging.debug("Deactivating existing user")
        sql, values = super().write_sql()
        sql = (
            "UPDATE public.{} " # nosec
            "SET active=False, updated_at='{}' WHERE id={}".format(
                self.get("user_table"),
                datetime.now(),
                self.get("user_id")
            )
        )
        return sql, values
