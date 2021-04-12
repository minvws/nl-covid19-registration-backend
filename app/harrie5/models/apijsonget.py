import queue
from .model import Model


class ApiJsonGet(Model):
    get_endpoint = "/"
    uuid_field = "id"
    _config_section = "main"

    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.get_response = get_response

    def __getattr__(self, name: str) -> object:
        if self.get_response is not None:
            if name in self.get_response:
                return self.get_response[name]
        return super().__getattr__(name)

    def write_sql(self):
        raise Exception("No write query defined")
