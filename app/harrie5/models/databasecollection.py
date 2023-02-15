import queue
from .databasequery import DatabaseQuery
from .databaserow import DatabaseRow


class DatabaseCollection(DatabaseQuery):
    def __init__(
        self,
        uuid: str,
        error_queue: queue.Queue,
        rows: list = None,
        row_class: DatabaseRow = None,
        query_args: list = None,
        **kwargs,
    ):
        super().__init__(uuid, error_queue, query_args, **kwargs)
        self.rows = rows if rows else []
        self.row_class = row_class

    def as_dict(self):
        exported_rows = {}
        for row in self.rows:
            exported_rows[getattr(row, "uuid")] = row.as_dict()
        return exported_rows
