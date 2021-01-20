import queue
from typing import Union
from app.harrie5.model import Message
import time
import logging
from requests import HTTPError
from app.harrie5.modules.thread import HarrieThread

from app.harrie5.utils.api import HarrieSession


class Get(HarrieThread):
    def __init__(self, cls: Message, errQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        """Get thread does not have/use inQueue, it retrieves data from
        harrie-4
        """
        super().__init__(outQueue=outQueue)
        self.errQueue = errQueue
        self.session = HarrieSession()
        self.api_get_random = cls.config['api_get_random']
        self.api_get_count = cls.config['api_get_count']
        self.api_get_id = cls.config['api_get_id']
        self.interval_max = int(cls.config['polling_interval_max'])
        self.cls = cls
        self.start()

    def run(self):
        interval = 1
        while True:
            try:
                curcount = int(self.session.get(self.api_get_count))
                if curcount < (self.outQueue.qsize() + 100):
                    # If there are less messages waiting then
                    # currently in the queue, wait for the queue
                    # to clear first
                    startWait = time.time()
                    interval = min(interval * 2, self.interval_max)
                    while (time.time() - startWait) < interval:
                        if self.outQueue.qsize() == 0:
                            break
                        # Sleep a little so other threads may start.
                        time.sleep(0.5)
                else:
                    interval = 1
                # Get a random message
                payload = self.session.get(self.api_get_random)
                uuid = payload['id']
                if self.work_in_progress(uuid):
                    # Already processing this one.
                    continue
                logging.debug('Processing msg#{}'.format(uuid))
                message = self.cls(uuid, payload, self.errQueue)
                logging.debug('Created msg#{}'.format(uuid))
                self.outQueue.put(message)
            except HTTPError as ex:
                status = ex.response.status_code
                if status == 404:
                    interval = min(interval * 2, self.interval_max)
                    time.sleep(interval)
                else:
                    # TODO: What if we get another response_code?
                    msg = 'Fatal: HTTP error {} on harrie-4'.format(status)
                    import sys

                    _, _, exc_traceback = sys.exc_info()
                    raise Exception(msg).with_traceback(exc_traceback)
