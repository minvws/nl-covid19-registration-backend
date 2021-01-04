import unittest
from unittest.mock import patch
from threading import Thread
import requests
import socket
import time
import json
from http.server import HTTPServer, BaseHTTPRequestHandler

from app.harrie5.modules import AdminRegistration

from tests.utils import RegexMatcher

import tests.__init__ as __init__
config = __init__.config

fakedata = {
    'id': '1',
    'name': 'pipo',
    'email': 'pipo@examle.com',
    'initial_password': 'SpraaklerarenMateriaal',
    'otp_url': ('otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&'
                'issuer=Bananie&algorithm=SHA1&digits=6&period=30')
}


class MockServerRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        # Return a response with an HTTP 200 status.
        self.send_response(requests.codes.ok)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        if self.path == RegexMatcher('^/administrator'):
            resp = json.dumps({
                k: v
                for k, v
                in fakedata.items()
                if k in ('initial_password', 'otp_url')})
            self.wfile.write(resp.encode('utf-8'))
        return

    def log_message(self, format, *args):
        """SILENCE!"""
        return


def get_free_port():
    s = socket.socket(socket.AF_INET, type=socket.SOCK_STREAM)
    s.bind(('localhost', 0))
    address, port = s.getsockname()
    s.close()
    return port


class TestAdminRegistration(unittest.TestCase):

    def setUp(self):
        # Configure mock server.
        self.mock_server_port = get_free_port()
        self.mock_url = 'http://localhost:{}'.format(self.mock_server_port)
        self.mock_server = HTTPServer(
            ('localhost', self.mock_server_port),
            MockServerRequestHandler)

        # Start running mock server in a separate thread.
        # Daemon threads automatically shut down when the main process exits.
        self.mock_server_thread = Thread(target=self.mock_server.serve_forever)
        self.mock_server_thread.setDaemon(True)
        self.mock_server_thread.start()

    @patch('psycopg2.connect')
    def test_register(self, mock_conn):
        config['AdminRegistration']['hosturl'] = self.mock_url
        cursor = mock_conn().cursor().__enter__()
        cursor.fetchall.side_effect = [
            [(fakedata['id'], fakedata['name'], fakedata['email'])],
            [], [], []]
        AdminRegistration(config)
        time.sleep(1)
        cursor.execute.assert_called()
        cursor.fetchall.assert_called()
        self.assertTrue(
            cursor.execute.call_args_list[0][0][0] == RegexMatcher(r'^select'),
            'Expected a select on cursor')
        self.assertTrue(
            cursor.execute.call_args_list[1][0][0] ==
            RegexMatcher(r'^update'),
            'Expected an update on cursor')
        mock_conn().commit.assert_called()

    def tearDown(self):
        pass
