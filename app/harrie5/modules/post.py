import queue
from typing import Union
import logging
from app.harrie5.model import ApiJsonPost
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.utils.api import HarrieSession


class Post(HarrieThread):  # pylint: disable=R0903
    def __init__(self, cls: ApiJsonPost, error_queue: Union[queue.Queue, None], in_queue: queue.Queue, out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.error_queue = error_queue
        self.session = HarrieSession()
        self.cls = cls
        self.start()
    
    def process(self, request: ApiJsonPost):
        endpoint = request.post_endpoint.format(request.uuid)
        self.session.post(endpoint, request.as_json())
        logging.debug("Posted %s#%s to endpoint %s", request.__class__.__name__, request.uuid, endpoint)
