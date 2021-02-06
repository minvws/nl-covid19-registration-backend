from typing import List
from app.harrie5.model import Message
from app.harrie5.modules.notify import Notify
import queue


class CleanQueue(Notify):
    def __init__(self, cls: Message, inQueues: List[queue.Queue]):
        """Notify thread does not have/use outQueue, it posts data to
        harrie-4. It can have multiple inQueue's
        """
        super().__init__(cls, inQueues)
        self.start()

    def process(self, message: Message):
        pass
