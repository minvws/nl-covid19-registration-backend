import queue
import time
import logging
from typing import Union
from app.harrie5.model import Message
from app.harrie5.modules.thread import DBThread



class DBGet(DBThread):
    def __init__(self, cls: Message, error_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        """Get thread does not have/use in_queue, it retrieves data from
        database
        """
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.start()

    def run(self):
        while True:
            sql = "SELECT external_id,orig_message FROM vaccinations where version is null"
            with self.connection.cursor() as cursor:
                cursor.execute(sql)
                for (uuid, payload) in cursor.fetchall():
                    logging.debug('Processing msg#%s', uuid)
                    message = self.cls(uuid, self.error_queue, payload)
                    logging.debug('Created msg#%s', uuid)
                    self.out_queue.put(message)
                self.connection.commit()
            time.sleep(600)
