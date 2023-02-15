from typing import Union
import queue
import logging
import sys

from app.harrie5.models.model import Model
from app.harrie5.modules.thread import DBThread


class ErrorHandler(DBThread):
    def __init__(self, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.start()

    def process(self, message: Model):
        logging.error(
            "An error occured while processing %s#%s: %s", message.__class__.__name__, message.uuid, message.error
        )
        if hasattr(message, "query_log_error"):
            try:
                query, values = message.query_log_error()
                self.db.execute_query(query, value_map=values)
            except Exception as error:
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
                self.put_on_out_queue(message)
            except Exception as error:
                _, _, exc_traceback = sys.exc_info()
                raise Exception('Fatal: An exception occurred while processing an error').with_traceback(
                    exc_traceback
                ) from error
            finally:
                self.in_queue.task_done()
