import re
from requests import Session, HTTPError
import urllib3
from app.harrie5.config import config

urllib3.disable_warnings(urllib3.exceptions.SubjectAltNameWarning)

class HarrieSession(Session):
    def __init__(self):
        super().__init__()
        hosturl = config['DEFAULT']['harrie4_host']
        self._host = hosturl.rstrip('/')
        self.cert = (config['DEFAULT']['harrie4_cert'], config['DEFAULT']['harrie4_key'])

    def join(self, path):
        return '{}/{}'.format(self._host, re.sub(r'/{2,}', '/', path.lstrip("/")))

    def request(self, method, path, content_type="application/json", **kwargs):  # pylint: disable=arguments-differ
        """Convenience wrapper, fixes url with host part and loads json"""
        headers = {'Content-Type': '{}'.format(content_type)}
        reply = super().request(method=method.upper(), headers=headers, url=self.join(path), **kwargs)
        reply.raise_for_status()  # Will raise an exception id status != 2xx
        if reply.status_code == 200:
            if reply.headers.get('content-type') == "application/json":
                return reply.json()
            else:
                return reply.content
        else:
            return None # Status codes in 2xx range that are not 200 will return nothing
