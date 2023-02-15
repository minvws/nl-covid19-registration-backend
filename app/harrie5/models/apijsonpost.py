import queue
from .model import Model
from app.harrie5.utils import jsonexport


class ApiJsonPost(Model):
    post_endpoint = "/"  # Note: including a {} in the post endpoint will insert the UUID (see post module)
    uuid_field = "id"
    _config_section = "main"

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.post_response = kwargs["post_response"] if "post_response" in kwargs else None

    def as_json(self, *args):
        if hasattr(self, "as_dict") and callable(self.as_dict):
            return jsonexport.dumps(self.as_dict(*args))
        raise Exception("No data available to POST")

    def write_sql(self):
        raise Exception("No write query defined")

    def __getattr__(self, name: str) -> object:
        if self.post_response is not None:
            if name in self.post_response:
                return self.post_response[name]
        return super().__getattr__(name)
