import queue
import json
from typing import Union
import logging
import requests

from app.harrie5.models.apijsonpost import ApiJsonPost
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.utils.api import HarrieSession

class Post(HarrieThread):  # pylint: disable=R0903
    def __init__(self,
                 cls: ApiJsonPost,
                 error_queue: Union[queue.Queue, None],
                 in_queue: queue.Queue,
                 out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, error_queue=error_queue)
        self.session = HarrieSession()
        self.cls = cls
        self.start()

    # We specified a more concrete name - pylint: disable=arguments-differ
    def process(self, request: ApiJsonPost):
        endpoint = request.post_endpoint.format(request.uuid)
        try:
            post_return = self.session.post(endpoint, request.as_json())
        except requests.exceptions.ConnectionError as exception:
            if hasattr(self.cls, "post_result"):
                self.cls.post_result = "Failed to connect to harrie-4"
            raise exception
        except requests.exceptions.HTTPError as exception:
            if hasattr(self.cls, "post_result"):
                self.cls.post_result = "Failed to submit data {}".format(exception.response.status_code)
            raise exception
        except requests.exceptions.RequestException as exception:
            if hasattr(self.cls, "post_result"):
                self.cls.post_result = "Unknown error while sending data to harrie-4"
            raise exception
        if hasattr(request, "post_result"):
            try:
                if hasattr(post_return, "decode"):
                    post_return = post_return.decode("utf-8")
                request.post_result = json.loads(post_return)
            except (ValueError, TypeError):
                request.post_result = post_return  # Already decoded in HarrieSession
        logging.debug("Posted %s#%s to endpoint %s", request.__class__.__name__, request.uuid, endpoint)
