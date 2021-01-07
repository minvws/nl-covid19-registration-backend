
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
        self.start()

    def run(self):
        from ..model import Message
        interval = 1
        interval_max = int(self.config['polling_interval_max'])
        while True:
            try:
                if self.message is not None:
                    # Special case, we're only processing one message
                    payload = self.session.get(
                        self.config['api_get_id'].format(id=self.message))
                else:
                    payload = self.session.get(self.config['api_get_random'])
                id = payload['id']
                logging.debug('Processing msg#{}'.format(id))
                message = Message(id, payload, self.errQueue)
                logging.debug('Created msg#{}'.format(id))
                self.outQueue.put(message)
                interval = 1
            except HTTPError as ex:
                status = ex.response.status_code
                if status == 404:
                    interval = min(interval*2, interval_max)
                    time.sleep(interval)
                else:
                    # TODO: What if we get another response_code?
                    msg = 'Fatal: HTTP error {} on harrie-4'.format(status)
                    raise Exception(msg).with_backtrace(ex.__traceback__)
