from requests import Session
from app.harrie5.config import config


class HarrieSession(Session):
    def __init__(self):
        super().__init__()
        hosturl = config['DEFAULT']['harrie4_host']
        self._host = hosturl.rstrip('/')
        self.cert = (config['DEFAULT']['harrie4_cert'], config['DEFAULT']['harrie4_key'])

    def join(self, path):
        return '{}/{}'.format(self._host, path.lstrip('/'))

    def request(self, method, path, content_type='json', **kwargs):  # pylint: disable=arguments-differ
        """Convenience wrapper, fixes url with host part and loads json"""
        headers = {'Content-Type': 'application/{}'.format(content_type)}
        reply = super().request(method=method.upper(), headers=headers, url=self.join(path), **kwargs)
        reply.raise_for_status()  # Will raise an exception id status != 200
        if content_type == 'json':
            return reply.json()
        return reply.content
