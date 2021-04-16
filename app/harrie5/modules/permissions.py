from typing import Union
import queue
import logging
from app.harrie5.models.model import Model
from app.harrie5.modules.thread import DBThread

class CheckPermission(DBThread):
    def __init__(self,
                 cls: Model,
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.start()

    def process(self, message):
        result, error_message = message.check_permission(self.connection)
        if not result:
            logging.warning('%s#%s failed the permissions check', message.__class__.__name__, message.uuid)
            raise Exception(error_message)
        logging.debug('%s#%s passed the permissions check', message.__class__.__name__, message.uuid)
