from typing import Union
import queue
import logging
from app.harrie5.model import Message
from app.harrie5.modules.thread import DBThread

class DatabaseReader(DBThread):
    def __init__(self, cls: Message, error_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None, query_args: list = ()):
        """Get thread does not have/use in_queue, it retrieves data from
        database
        """
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.query_args = query_args
        self.start()

    def run(self):
        with self.connection.cursor() as cursor:
            query = self.cls.sql(*self.query_args)
            logging.debug("Query: %s", query)
            cursor.execute(query)
            for row_data in cursor.fetchall():
                row = self.cls.get_dict(row_data)
                uuid = row.pop("external_id")
                payload = row.pop("payload")
                logging.debug('Processing msg#%s', uuid)
                message = self.cls(uuid, payload, self.error_queue, row)
                logging.debug('Created msg#%s', uuid)
                self.out_queue.put(message)
            self.connection.commit()
        self.out_queue.put("stop")
