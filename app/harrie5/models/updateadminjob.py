import queue
import logging
from datetime import datetime
from .userjobrow import UserJobRow


class UpdateAdminJob(UserJobRow):
    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)

        # writing administrators
        # Key is column name, value is field name
        self.write_columns = {
            "name": "name",
            "email": "email",
            "phone": "phone",
            "location": "location",
            "street_address": "street_address",
            "zipcode": "zipcode",
            "city": "city",
            "country": "country",
        }

    @classmethod
    def sql(cls, *args):
        sql = (
            "SELECT {} FROM {} WHERE (resolved_at is null and job_type = 'update' and failed = false)".format(  # nosec
                ", ".join(cls.table_columns), "public.account_jobs"
            )
        )
        return sql

    def write_sql(self):
        logging.debug("Updating existing administrator")
        keys = list(self.write_columns.keys())
        sql, values = super().write_sql()
        sql = "UPDATE public.administrators " "SET {} = %s, updated_at='{}' WHERE id = %s".format(  # nosec
            " = %s, ".join(keys), datetime.now()
        )
        values.append(self.get("user_id"))
        return sql, values
