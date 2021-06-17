import json
from datetime import datetime
from app.harrie5.utils import jsonexport
from app.harrie5.config import config
from .userjobrow import UserJobRow


class UpdateOrganisationJob(UserJobRow):
    _config_section = "Organisations"
    post_endpoint = config[_config_section]['api_post_update_organisation']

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
        sql = ("SELECT {} FROM {} WHERE (status = 'updated' and resolved_at is not null)".format(  # nosec
            ", ".join(cls.table_columns),
            "public.organisations"
        ))
        return sql

    def find_sql(self):
        sql = "SELECT id FROM public.organisations WHERE id = %s"
        return sql, [self.uuid]

    def update_sql(self, record_id):
        return (
            "UPDATE public.organisations "
            "SET updated_at=%s, "
            "status = 'ready' "
            "where id=%s"
        ), [datetime.now(), record_id]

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
            "UPDATE public.organisations "
            "SET resolved_at = %s, "
            "status = 'failed', "
            "failed_reason = %s "
            "where id=%s"
        ), [datetime.now(),
            json.dumps(error_response),
            self.uuid]
