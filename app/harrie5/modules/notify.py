

from requests import Session as _Session
from datetime import datetime
import logging
import queue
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


class Notify(Thread):
    def __init__(self, inQueues, config=None):
        """Notify thread does not have/use outQueue, it posts data to
        harrie-4. It can have multiple inQueue's
        """
        super().__init__(config=config)
        self.queues = inQueues
        self.session = Session(hosturl=self.config['hosturl'],
                               cert=self.config['cert'],
                               key=self.config['key'])
        self.api_sync = self.config['api_sync']
        self.start()

    def process(self, message):
        retVal = self.session.post(self.api_sync.format(id=message.uuid))
        if not retVal['success']:
            msg = 'Syncing unsuccesful for message #{}'.format(message.uuid)
            raise Exception(msg)
        if message.notification:
            notification = {
                "registrant": message.registrant,
                "datetime": datetime.now(),
                "message": message.notification
            }
            retVal = self.session.post(
                self.api_notification,
                data=notification)

    def run(self):
        """Notify uses a different run loop, it can receive work
        from multiple queues
        """
        while True:
            # Use a copy of queues, as stopped queues will be removed.
            for currentQueue in self.queues[:]:
                try:
                    message = currentQueue.get(timeout=0)
                    if message == 'stop':
                        self.queues.remove(currentQueue)
                        logging.debug('Removing stopped queue')
                        continue
                    logging.debug('Processing msg#{}'.format(message.uuid))
                    try:
                        self.processing(message.uuid)
                        self.process(message)
                    except Exception as ex:
                        if message.error:
                            # This message already was in error. can't put it
                            # back on the error queue. now what?
                            logging.warning((
                                'While processing failed msg#{} '
                                'an exception occurred').format(message.uuid))
                            pass
                        else:
                            message.setError(str(ex))
                    finally:
                        self.work_done(message.uuid)
                        currentQueue.task_done()
                except queue.Empty:
                    # Nothing to do on this queue
                    pass
            if len(self.queues) == 0:
                # When we reach this point all queues are stopped
                # no need to go on.
                break
