import logging
from datetime import datetime
from .userjobrow import UserJobRow


class CleanInitialCredentialsJob(UserJobRow):
    @classmethod
    def sql(cls, *args):
        sql = (
            "SELECT {} FROM {} "  # nosec
            "WHERE (resolved_at is null and job_type = 'clean_initial_credentials' and failed = false)".format(
                ", ".join(cls.table_columns), cls.account_jobs_table
            )
        )
        return sql

    def write_sql(self):
        logging.debug("Cleaning initial credentials")
        sql, values = super().write_sql()
        sql = (
            "UPDATE public.administrators "  # nosec
            "SET initial_password = NULL, "
            "updated_at = '{}', "
            "otp_url = NULL "
            "WHERE id = {}".format(datetime.now(), self.get("user_id"))
        )

        return sql, values
