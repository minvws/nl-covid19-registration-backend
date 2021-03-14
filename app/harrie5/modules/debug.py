import queue
from typing import Union
import logging
from app.harrie5.model import HarrieModel
from app.harrie5.modules.thread import HarrieThread

class Debug(HarrieThread):
    def __init__(self, cls: HarrieModel, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None, name: str = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.name = name
        self.start()

    def process(self, message: HarrieModel):
        logging.debug("Object %s#%s passed by %s", message.__class__.__name__, message.uuid, self.name)
