import unittest
from unittest.mock import patch, Mock
import socket
from threading import Thread
import queue
import time
import json
import requests
from http.server import BaseHTTPRequestHandler, HTTPServer
from base64 import b64decode
from Crypto.Cipher import AES


from app.harrie5.modules import Get
from app.harrie5.modules.get import Session
from app.harrie5.modules import Error
from app.harrie5.modules import DecryptSMIME
from app.harrie5.modules import DecryptEC
from app.harrie5.modules import Validate
from app.harrie5.modules import Write

from tests.utils import RegexMatcher

import tests.__init__ as __init__
config = __init__.config

AESKEY = b'kZXbqaiNff2SGmal+FmHbzDHg22nZm8VM5PSiVZgk98='
IV = b'7kO9C18UtW7v1kQqqsy1bg=='
AES_VALUE = AES.new(b64decode(AESKEY), AES.MODE_CBC, b64decode(IV))


class MockServerRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Return a response with an HTTP 200 status.
        if self.path == '/first':
            self.send_response(requests.codes.ok)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            with open('test.msg', 'r') as infile:
                self.wfile.write(infile.read().encode())
        else:
            self.send_response(requests.codes.not_found)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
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


class TestPath(unittest.TestCase):

    def setUp(self):
        # Configure mock server.
        self.mock_server_port = get_free_port()
        self.mock_url = 'http://localhost:{}'.format(self.mock_server_port)
        self.mock_server = HTTPServer(
            ('localhost', self.mock_server_port), MockServerRequestHandler)

        # Start running mock server in a separate thread.
        # Daemon threads automatically shut down when the main process exits.
        self.mock_server_thread = Thread(target=self.mock_server.serve_forever)
        self.mock_server_thread.setDaemon(True)
        self.mock_server_thread.start()

    @patch('psycopg2.connect')
    @patch('app.harrie5.modules.decryptsmime.KeySession')
    @patch('Crypto.Cipher.AES.new')
    def test_get_message(self, mock_aes, mock_sess, mock_conn):
        mock_aes.return_value = AES_VALUE
        mock_sess().__enter__().priv.decrypt.return_value = ''
        Session.join = Mock()
        Session.join.side_effect = [
            '{}/first'.format(self.mock_url),
            '{}/other'.format(self.mock_url),
            '{}/other'.format(self.mock_url),
            '{}/other'.format(self.mock_url)
        ]
        cursor = mock_conn().cursor().__enter__()
        errorQueue = queue.Queue()
        getter = Get(errorQueue, config=config)
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in getter'):
            errorQueue.get(timeout=0)
        decrypterSMIME = DecryptSMIME(getter.outQueue, config=config)
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in decryptSMIME'):
            errorQueue.get(timeout=0)
        decrypterEC = DecryptEC(decrypterSMIME.outQueue, config=config)
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in decryptEC'):
            errorQueue.get(timeout=0)
        validator = Validate(decrypterEC.outQueue, config=config)
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in validate'):
            errorQueue.get(timeout=0)
        Write(validator.outQueue, config=config)
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in Write'):
            errorQueue.get(timeout=0)
        # message id should be '1234'
        # self.assertEqual(newMessage.id, '1234')
        # message.bsn should be '000000024'
        # self.assertEqual(newMessage.bsn, b'000000024')
        time.sleep(1)
        cursor.execute.assert_called()
        self.assertTrue(
            cursor.execute.call_args[0][0] == RegexMatcher(r'^insert'),
            'Expected an insert on cursor')
        self.assertFalse(
            cursor.execute.call_args[0][0] ==
            RegexMatcher(r'^insert into errors '),
            'Detected an insert on errors table')

    def tearDown(self):
        pass
