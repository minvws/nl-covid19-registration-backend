import queue
from typing import Union
from app.harrie5.model import Message
import time
import logging
from app.harrie5.modules.thread import DBThread
import psycopg2



class DBGet(DBThread):
    def __init__(self, cls: Message, errQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        """Get thread does not have/use inQueue, it retrieves data from
        database
        """
        super().__init__(outQueue=outQueue)
        self.errQueue = errQueue
        self.cls = cls
        self.start()

    def run(self):
        while True:
            sql = "SELECT external_id,orig_message FROM vaccinations where version is null"
            with self.connection.cursor() as cursor:
                cursor.execute(sql)
                for (uuid, payload) in cursor.fetchall():
                    logging.debug('Processing msg#{}'.format(uuid))
                    message = self.cls(uuid, payload, self.errQueue)
                    logging.debug('Created msg#{}'.format(uuid))
                    self.outQueue.put(message)
                self.connection.commit()
            time.sleep(600)
