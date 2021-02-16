from typing import List
import queue
from app.harrie5.model import Message
from app.harrie5.modules.notify import Notify


class CleanQueue(Notify):
    def __init__(self, cls: Message, in_queues: List[queue.Queue]):  # pylint: disable=useless-super-delegation
        """Notify thread does not have/use out_queue, it posts data to
        harrie-4. It can have multiple in_queue's
        """
        super().__init__(cls, in_queues)

    def process(self, message: Message):
        pass
