import re
from requests import Session
from requests.exceptions import HTTPError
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
        content = None
        if reply.headers.get('content-type') == "application/json":
            content = reply.json()
        elif reply.content:
            content = reply.content
        try:
            reply.raise_for_status()  # Will raise an exception id status != 2xx
            if reply.status_code == 200:
                return content
            return None
        except HTTPError as ex:
            if content:
                msg = "Got an error response from {}: {}".format(path, content)
                raise HTTPError(msg, response=ex.response, request=ex.request) from ex
            raise ex
