from typing import Union
import queue
import logging
from app.harrie5.model import HarrieModel
from app.harrie5.modules.thread import HarrieThread

class SetDone(HarrieThread):
    def __init__(self, cls: HarrieModel, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, set_finished=False)
        self.cls = cls
        self.start()
    
    def process(self, message):
        message.set_done()
        logging.debug('Set state to done for %s#%s', message.__class__.__name__, message.uuid)

class SetFailed(HarrieThread):
    def __init__(self, cls: HarrieModel, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, set_finished=False)
        self.cls = cls
        self.start()
    
    def process(self, message):
        message.set_failed()
        logging.debug('Set state to failed for %s#%s', message.__class__.__name__, message.uuid)
