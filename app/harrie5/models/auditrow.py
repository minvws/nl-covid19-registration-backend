import queue
from .databaserow import DatabaseRow


def sql_data(filters, prefix=""):
    wheres = []
    values = []
    for item in filters:
        value = filters[item]
        if isinstance(value, list):
            # list
            wheres += ["{}{} ".format(prefix, item) + "in %s"]
            values += [tuple(value)]
        elif isinstance(value, tuple) and value:
            # tuple (range)
            if value[0] is not None:
                wheres += ["{}{} ".format(prefix, item) + ">= %s"]
                values += [value[0]]
            if len(value) > 1 and value[1] is not None:
                wheres += ["{}{} ".format(prefix, item) + "<= %s"]
                values += [value[1]]
        elif value:
            # value
            wheres += ["{}{} ".format(prefix, item) + "= %s"]
            values += [value]
        else:
            # NULL
            wheres += ["{}{} ".format(prefix, item) + "is null"]
    return wheres, values


class AuditRow(DatabaseRow):
    uuid_field = "id"

    table_columns = [
        "id",
        "user_email",
        "request",
        "created_at",
        "bsn_external",
        "event_code",
        "action_code",
        "failed",
        "allowed_admin_view",
        "full_count",
    ]

    @classmethod
    def sql(cls, filters):
        limit = filters.pop("limit")
        offset = filters.pop("offset")
        if "organisation" in filters:
            org = filters.pop("organisation")
            return cls.organisation_sql(org, filters)
        sql_base = "SELECT {}, count(*) OVER() AS full_count, MAX(id) OVER() as max_id FROM public.audit_trails".format(  # nosec
            ', '.join(cls.table_columns[0:-1])
        )  # nosec
        for key in filters.keys():
            if key not in cls.table_columns:
                raise Exception("Invalid filter column in request ({})".format(key))
        wheres, values = sql_data(filters)
        if offset:
            wheres += ["id < %s"]
            values += [offset]
        return (
            sql_base
            + (' {}{} ORDER BY id DESC LIMIT {};'.format("WHERE " if wheres else "", " AND ".join(wheres), limit))
        ), values

    @classmethod
    def organisation_sql(cls, organisation, filters):
        wheres, values = sql_data(filters, "at.")
        sql = """SELECT 0 AS id, MAX(at.id) AS max_id, at.user_email, at.action_code, at.event_code,
            COUNT(*) AS grouped_count,
            COUNT(*) FILTER (WHERE failed = TRUE) AS failed_count
            FROM public.audit_trails at, registrants r
            WHERE at.user_email = r.email AND r.created_by =
            (SELECT r.external_id FROM registrants r, administrators a WHERE
            a.organisation = %s AND a.email = r.email)
            """  # nosec
        if wheres:
            sql += ' AND {} '.format(" AND ".join(wheres))
        sql += "GROUP BY at.user_email, at.action_code, at.event_code ORDER BY at.user_email, at.event_code, at.action_code;"
        return sql, [organisation] + values

    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        self.request_uuid = kwargs["request_uuid"] if "request_uuid" in kwargs else None
        self.collection = kwargs["collection"] if "collection" in kwargs else None

        self.user_email = row.get("user_email", None)
        self.request = row.get("request", None)
        self.created_at = row.get("created_at", None)
        self.bsn_external = row.get("bsn_external", None)
        self.event_code = row.get("event_code", None)
        self.action_code = row.get("action_code", None)
        self.failed = row.get("failed", None)
        self.event_code = row.get("event_code", None)
        self.grouped_count = row.get("grouped_count", None)
        self.failed_count = row.get("failed_count", None)
        self.max_id = row.get("max_id", None)
        self.request_id = uuid

    def as_dict(self):
        return {
            "user_email": self.user_email,
            "request": self.request,
            "created_at": self.created_at,
            "bsn_external": self.bsn_external,
            "event_code": self.event_code,
            "action_code": self.action_code,
        }
