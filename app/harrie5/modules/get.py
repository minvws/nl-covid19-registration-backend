
import time
import logging
from requests import Session as _Session
from requests import HTTPError
from .thread import Thread


class Session(_Session):
    def __init__(self, hosturl=None, cert=None, key=None):
        super().__init__()
        self._host = hosturl if hosturl[-1] != '/' else hosturl[:-1]
        self.cert = (cert, key)

    def join(self, path):
        path = path[1:] if path[0] == '/' else path
        return '{}/{}'.format(self._host, path)

    def request(self, method, path, content_type='json', **kwargs):
        """Convenience wrapper, fixes url with host part and loads json
        """
        headers = {'Content-Type': 'application/{}'.format(content_type)}
        reply = super().request(method=method.upper(), headers=headers,
                                url=self.join(path), **kwargs)
        reply.raise_for_status()  # Will raise an exception id status != 200
        if content_type == 'json':
            return reply.json()
        return reply.content


class Get(Thread):
    def __init__(self, errQueue, outQueue=None, config=None, message=None):
        """Get thread does not have/use inQueue, it retrieves data from
        harrie-4
        """
        super().__init__(outQueue=outQueue, config=config)
        self.errQueue = errQueue
        self.session = Session(hosturl=self.config['hosturl'],
                               cert=self.config['cert'],
                               key=self.config['key'])
        self.message = message
        self.api_get_random = self.config['api_get_random']
        self.api_get_count = self.config['api_get_count']
        self.api_get_id = self.config['api_get_id']
        self.interval_max = int(self.config['polling_interval_max'])
        self.start()

    def run(self):
        from ..model import Message
        interval = 1
        while True:
            try:
                curcount = int(self.session.get(self.api_get_count))
                if self.message is not None:
                    # Special case, we're only processing one message
                    payload = self.session.get(
                        self.api_get_id.format(id=self.message))
                else:
                    if curcount < (self.outQueue.qsize() + 100):
                        # If there are less messages waiting then
                        # currently in the queue, wait for the queue
                        # to clear first
                        startWait = time.time()
                        interval = min(interval*2, self.interval_max)
                        while (time.time() - startWait) < interval:
                            if self.outQueue.qsize() == 0:
                                break
                            # Sleep a little so other threads may start.
                            time.sleep(.5)
                    else:
                        interval = 1
                    # Get a random message
                    payload = self.session.get(self.api_get_random)
                uuid = payload['id']
                if self.work_in_progress(uuid):
                    # Already processing this one.
                    continue
                logging.debug('Processing msg#{}'.format(uuid))
                message = Message(uuid, payload, self.errQueue)
                logging.debug('Created msg#{}'.format(uuid))
                self.outQueue.put(message)
            except HTTPError as ex:
                status = ex.response.status_code
                if status == 404:
                    interval = min(interval*2, self.interval_max)
                    time.sleep(interval)
                else:
                    # TODO: What if we get another response_code?
                    msg = 'Fatal: HTTP error {} on harrie-4'.format(status)
                    import sys
                    _, _, exc_traceback = sys.exc_info()
                    raise Exception(msg).with_traceback(exc_traceback)
