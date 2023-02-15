import re
import time
from requests import Session
from requests.exceptions import HTTPError, ChunkedEncodingError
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

    def post(self, url, data=None, json=None, **kwargs):
        for attemt_no in range(25):
            try:
                return super().post(url, data=data, json=json, **kwargs)
            except ChunkedEncodingError as encoding_error:
                stw = str(encoding_error)[2:45]
                if stw != "Connection broken: ConnectionResetError(54,":
                    raise encoding_error
                time.sleep(attemt_no / 100)
        return super().post(url, data=data, json=json, **kwargs)
