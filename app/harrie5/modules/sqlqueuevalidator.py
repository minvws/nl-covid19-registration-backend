import queue
from typing import Union
import psycopg2  # pylint: disable=unused-import #noqa: F401

from app.harrie5.models.model import Model
from app.harrie5.modules.thread import DBThread


class SqlQueueValidator(DBThread):
    def __init__(self,
                 cls: Model,
                 in_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None,
                 error_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, error_queue=error_queue)
        self.cls = cls
        self.start()

    def put_on_out_queue(self, message: Model):
        # Organisation could be null / optional
        if not message.fields_data.get("organisation"):
            self.out_queue.put(message)
            return

        with self.connection.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            sql, values = message.validate_sql()
            cursor.execute(sql, values)

            validate_result = message.validate(cursor.fetchall())
            self.connection.commit()
            if validate_result:
                self.out_queue.put(message)
