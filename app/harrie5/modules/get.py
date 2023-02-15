import queue
from typing import Union
import logging
import sys
import requests
from requests import HTTPError
from app.harrie5.models.message import Message
from app.harrie5.models.apijsonget import ApiJsonGet
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.utils.api import HarrieSession


class Get(HarrieThread):  # pylint: disable=R0903
    def __init__(self, cls: Message, error_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        """Get thread does not have/use in_queue, it retrieves data from
        harrie-4
        """
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.session = HarrieSession()
        self.api_get_random = cls.config['api_get_random']
        self.api_get_count = cls.config['api_get_count']
        self.api_get_id = cls.config['api_get_id']
        self.interval_max = int(cls.config['polling_interval_max'])
        self.cls = cls
        self.start()

    def run(self):
        interval = 1
        while not self.stop_event.is_set():
            try:
                curcount = int(self.session.get(self.api_get_count))
                self.wait_for_empty_out_queue(curcount, self.interval_max)
                # Get a random message
                payload = self.session.get(self.api_get_random)
                uuid = payload['id']
                if self.cls.get_worklist().get_busy(uuid):
                    # Already processing this one.
                    continue
                logging.debug('Processing %s#%s', self.cls.__name__, uuid)
                message = self.cls(uuid, self.error_queue, payload)
                message.set_processing(self.name)
                logging.debug('Created %s#%s', message.__class__.__name__, message.uuid)

                self.put_on_out_queue(message)
            except HTTPError as ex:
                status = ex.response.status_code
                if status == 404:
                    interval = min(interval * 2, self.interval_max)
                    self.sleep(interval)
                else:
                    msg = 'Fatal: HTTP error {} on harrie-4'.format(status)

                    _, _, exc_traceback = sys.exc_info()
                    raise Exception(msg).with_traceback(exc_traceback)


class SimpleGet(HarrieThread):  # pylint: disable=R0903
    def __init__(
        self, cls: ApiJsonGet, error_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None
    ):
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.session = HarrieSession()
        self.interval_max = int(cls.config['polling_interval_max'])
        self.endpoint = cls.get_endpoint
        self.cls = cls
        self.start()

    def run(self):
        interval = 1
        while not self.stop_event.is_set():
            self.sleep(interval)
            if self.stop_event.is_set():
                break
            try:
                data = self.session.get(self.endpoint)
                if data:
                    interval = 1
                    uuid = data.pop(self.cls.uuid_field)
                    if self.cls.get_worklist().get_busy(uuid):
                        # Already processing this one.
                        continue
                    logging.debug('Processing %s#%s', self.cls.__name__, uuid)
                    message = self.cls(uuid, self.error_queue, data)
                    if not message.error:
                        logging.debug('Created %s#%s', self.cls.__name__, uuid)
                        self.put_on_out_queue(message)
                else:  # No data received
                    interval = min(interval * 2, self.interval_max)
                    logging.debug("No requests waiting, idle (waiting for %s seconds)", interval)
            except HTTPError as ex:
                status = ex.response.status_code
                if status == 404:  # Not found
                    interval = min(interval * 2, self.interval_max)
                else:
                    msg = 'Fatal: HTTP error {} on harrie-4'.format(status)
                    _, _, exc_traceback = sys.exc_info()
                    raise Exception(msg).with_traceback(exc_traceback)
            except requests.ConnectionError:
                logging.debug("Connection error, sleeping as much as possible (%s seconds)", self.interval_max)
                interval = self.interval_max
