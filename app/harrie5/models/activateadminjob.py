import queue
import logging
from datetime import datetime
from app.harrie5.utils import jsonexport
from app.harrie5.config import config
from .userjobrow import UserJobRow


class ActivateAdminJob(UserJobRow):

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        
        self.post_endpoint = config[self._config_section]['api_post_activate_user']

    @classmethod
    def sql(cls, *args):
        sql = ("SELECT {} FROM {} WHERE (resolved_at is null and job_type = 'activate' and failed = false)".format( # nosec
            ", ".join(cls.table_columns),
            "public.account_jobs"
        ))
        return sql

    def as_json(self):
        return jsonexport.dumps({
            "user_email": self.get("email")
        })

    def write_sql(self):
        logging.debug("Activating existing user")
        sql, values = super().write_sql()
        sql = (
            "UPDATE public.{} " # nosec
            "SET active=True, updated_at='{}' WHERE id={}".format(
                self.get("user_table"),
                datetime.now(),
                self.get("user_id")
            )
        )

        return sql, values
