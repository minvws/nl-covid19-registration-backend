from typing import Union
from app.harrie5.model import Message
import queue
import logging
import json
from datetime import datetime
from app.harrie5.modules.thread import DBThread

from app.harrie5.config import config


class Error(DBThread):
    def __init__(self, inQueue: Union[queue.Queue, None] = None, outQueue: Union[queue.Queue, None] = None):
        if inQueue is None:
            self.queuelimit = int(config['DEFAULT']['queuelimit'])
            super().__init__(queue.Queue(self.queuelimit), outQueue)
        else:
            super().__init__(inQueue, outQueue)
        self.start()

    def process(self, message: Message):
        logging.debug('Received msg#{}: {}'.format(message.uuid, message.error))
        with self.connection.cursor() as cursor:
            values = (
                message.uuid,
                datetime.now(),
                message.stage,
                message.error,
                message.exception,
                json.dumps(message.payload),
            )
            sql = (
                'insert into failed_registrations'
                '(external_id, failed_at, source, error, exception, payload)'
                'values (%s, %s, %s, %s, %s, %s)'
            )
            try:
                cursor.execute(sql, values)
            except Exception:
                self.connection.rollback()
                raise
            else:
                self.connection.commit()

    def run(self):
        """Error uses a different run loop, to prevent loops."""
        while True:
            logging.debug('Run start loop')
            message = self.inQueue.get()
            if message == 'stop':
                logging.debug('Stopping')
                break
            logging.debug('Processing msg#{}'.format(message.uuid))
            try:
                self.process(message)
                if self.outQueue is not None:
                    self.outQueue.put(message)
            except Exception:
                import sys

                _, _, exc_traceback = sys.exc_info()
                raise Exception('Fatal: An exception occurred while processing an error').with_traceback(exc_traceback)
            finally:
                self.inQueue.task_done()
