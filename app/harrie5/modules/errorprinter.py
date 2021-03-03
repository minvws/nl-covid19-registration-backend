import queue
import logging
import sys
from typing import Union
from app.harrie5.config import config
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.model import Message

class ErrorPrinter(HarrieThread):
    def __init__(self, in_queue: Union[queue.Queue, None] = None, out_queue: Union[queue.Queue, None] = None):
        if in_queue is None:
            self.queuelimit = int(config['DEFAULT']['queuelimit'])
            super().__init__(queue.Queue(self.queuelimit), out_queue)
        else:
            super().__init__(in_queue, out_queue)
        self.start()

    def process(self, message: Message):
        logging.error("Failed to export %s: %s", message.uuid, message.payload)

    def run(self):
        """Error uses a different run loop, to prevent loops."""
        while True:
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
                raise Exception('Fatal: An exception occurred while processing an error').with_traceback(
                    exc_traceback
                ) from error
            finally:
                self.in_queue.task_done()
