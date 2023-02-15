import queue
from typing import Union
import logging
from app.harrie5.models.model import Model
from app.harrie5.modules.thread import HarrieThread


class Debug(HarrieThread):

    # pylint: disable=line-too-long, unused-argument
    def __init__(
        self,
        cls: Model,
        in_queue: Union[queue.Queue, None],
        out_queue: Union[queue.Queue, None] = None,
        name: str = None,
    ):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.name = name
        self.start()

    def process(self, message: Model):
        logging.debug("Object %s#%s passed by %s", message.__class__.__name__, message.uuid, self.name)
