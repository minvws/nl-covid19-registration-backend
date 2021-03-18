from typing import Union
import queue
import logging
import json
import sys
from datetime import datetime
from app.harrie5.model import Message
from app.harrie5.modules.thread import DBThread
from app.harrie5.config import config


class ErrorHandler(DBThread):
    def __init__(self, in_queue: Union[queue.Queue, None] = None, out_queue: Union[queue.Queue, None] = None):
        if in_queue is None:
            self.queuelimit = int(config['DEFAULT']['queuelimit'])
            super().__init__(queue.Queue(self.queuelimit), out_queue)
        else:
            super().__init__(in_queue, out_queue)
        self.start()

    def process(self, message: Message):
        logging.debug('Received msg#%s: %s', message.uuid, message.error)
        try:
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
                cursor.execute(sql, values)
            self.connection.commit()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: Failed to insert failed registration') from error
                

    def run(self):
        """ErrorHandler uses a different run loop, to prevent loops."""
        while not self.stop_event.is_set():
            logging.debug('Run start loop')
            message = self.in_queue.get()
            if message == 'stop':
                logging.debug('Stopping')
                break
            logging.debug('Processing msg#%s', message.uuid)
            try:
                self.process(message)
                if self.out_queue is not None:
                    self.out_queue.put(message)
            except Exception as error:
                _, _, exc_traceback = sys.exc_info()
                raise Exception('Fatal: An exception occurred while processing an error')\
                    .with_traceback(exc_traceback) from error
            finally:
                self.in_queue.task_done()
