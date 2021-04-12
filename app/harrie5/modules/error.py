from typing import Union
import queue
import logging
import json
import sys
from datetime import datetime
from app.harrie5.models.model import Model
from app.harrie5.modules.thread import DBThread
from app.harrie5.config import config


class ErrorHandler(DBThread):
    def __init__(self, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.start()

    def process(self, message: Model):
        logging.error("An error occured while processing %s#%s: %s", message.__class__.__name__, message.uuid, message.error)
        if hasattr(message, "query_log_error"):
            try:
                query, values = message.query_log_error()
                with self.connection.cursor() as cursor:
                    cursor.execute(query, values)
                self.connection.commit()
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: Failed to log error') from error

    def run(self):
        """ErrorHandler uses a different run loop, to prevent loops."""
        while not self.stop_event.is_set():
            logging.debug('Run start loop')
            message = self.in_queue.get()
            if message == 'stop':
                logging.debug('Stopping')
                break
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
