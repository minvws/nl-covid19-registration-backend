import queue
from .model import Model


class DatabaseQuery(Model):
    def __init__(self, uuid: str, error_queue: queue.Queue, query_args: list, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.query_args = query_args
