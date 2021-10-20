import queue
import json
import logging
import uuid
from datetime import datetime
import psycopg2
from .message import Message
from app.harrie5.config import config
from app.harrie5.utils import jsonexport


class AccountJobSyncRequest(Message):
    _config_section = "AdminRegistration"
    get_endpoint = config[_config_section]['api_get_unsynced_account_jobs']
    post_endpoint = config[_config_section]['api_post_sync_account_job']
    uuid_field = "id"
    query_args = []
    failed = False

    write_columns = {
        "id": "id",
        "user_id": "user_id",
        "fields_data": "fields_data",
        "user_table": "user_table",
        "response_data": "response_data",
        "job_type": "job_type",
        "failed": "failed",
        "resolved_at": "resolved_at",
        "created_at": "created_at",
        "updated_at": "updated_at",
        "email": "email"
    }

    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, get_response, **kwargs)
        self.orig_request = get_response
        self._connection = None

    @property
    def connection(self):
        # TODO: This is not great, but a minimal solution to the following issue
        # The user_id of the administrator is not known coming from the frontend
        if self._connection is None:
            # Get relevant DB items from config
            self._connection = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})
        return self._connection

    def as_json(self, *args):
        return jsonexport.dumps({
            "id": self.uuid,
            "failed": self.failed
        })

    def query_log_error(self):
        return (
            "UPDATE public.account_job_requests "
            "SET rejected_at=%s "
            "where id=%s"
        ), [datetime.now(), self.uuid]

    def write_sql(self):
        keys = list(self.write_columns.keys())
        user_id = None
        email = self.orig_request.get("email")
        user_table = "registrants" if self.orig_request.get("user_table") == "registrants" else "administrators"

        with self.connection.cursor(cursor_factory = psycopg2.extras.DictCursor) as cursor:
            find_sql = (
                "SELECT id FROM public.{} where email='{}'".format(user_table, email) # nosec
            )
            cursor.execute(find_sql)
            user_id = cursor.fetchone()

            if not user_id:
                self.connection.rollback()
                self.failed = True
                logging.error("Unable to find {} in table: {}".format(email, user_table))
                return "", []
            self.connection.commit()

        sql = (
            "INSERT INTO public.account_job_requests " # nosec
            "({}) VALUES ({}) RETURNING id;"
            .format(
            ", ".join(keys),
            ', '.join(['%s'] * len(self.write_columns)))
        )

        return sql, [
            # id
            str(uuid.uuid4()),
            # user id
            user_id[0],
            # fields data
            json.dumps({
                "email": email
            }),
            # user table
            user_table,
            # response_data
            json.dumps({}),
            # job_type
            self.orig_request.get("job_type"),
            # failed
            False,
            # resolved_at
            None,
            # created at
            str(datetime.now()),
            None,
            # email
            email
        ]
