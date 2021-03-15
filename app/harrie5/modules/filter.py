import queue
from typing import Union
import logging
from app.harrie5.model import HarrieModel
from app.harrie5.modules.thread import HarrieThread

class Filter(HarrieThread):
    def __init__(self, cls: HarrieModel, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None, filters: dict = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.cls = cls
        self.filters = filters # Note: when filters is None and a collection class is known then the filters from the collection class will be used
        self.start()

    def process(self, message: HarrieModel):
        passes_filter = message.filter(self.filters)
        logging.debug("%s#%s %s the filter", message.__class__.__name__, message.uuid, "passes" if passes_filter else "is blocked by")
