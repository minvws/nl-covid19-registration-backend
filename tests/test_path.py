import unittest
from unittest.mock import patch, Mock
import socket
from threading import Thread
import queue
import time
import requests
from http.server import BaseHTTPRequestHandler, HTTPServer
from base64 import b64decode
from Crypto.Cipher import AES
import logging

from app.harrie5.modules import Get
from app.harrie5.modules.get import Session
# from app.harrie5.modules import Error
from app.harrie5.modules import DecryptSMIME
from app.harrie5.modules import DecryptEC
from app.harrie5.modules import Validate
from app.harrie5.modules import Enrich
from app.harrie5.modules import Notify
from app.harrie5.modules import Write

from tests.utils import RegexMatcher

import tests.__init__ as __init__
config = __init__.config

AESKEY = b'kZXbqaiNff2SGmal+FmHbzDHg22nZm8VM5PSiVZgk98='
IV = b'7kO9C18UtW7v1kQqqsy1bg=='
AES_VALUE = AES.new(b64decode(AESKEY), AES.MODE_CBC, b64decode(IV))

logging.basicConfig(
    level=getattr(logging, config['main']['loglevel']),
    format=config['main']['logformat'])

logging.getLogger("zeep").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)


class MockServerRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Return a response with an HTTP 200 status.
        if self.path == '/' + config['Get']['api_get_random']:
            # Return a response with an HTTP 200 status.
            self.send_response(requests.codes.ok)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            with open('test.msg', 'r') as infile:
                self.wfile.write(infile.read().encode())
        elif self.path == '/' + config['Get']['api_get_count']:
            self.send_response(requests.codes.ok)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(b'0')
        else:
            # Return a response with an HTTP 404 status.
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

    def side_effect_join(self, path):
        return '{}/{}'.format(self.mock_url, path)

    @patch('psycopg2.connect')
    @patch('app.harrie5.modules.decryptsmime.HSM')
    @patch('Crypto.Cipher.AES.new')
    def test_get_message(self, mock_aes, mock_hsm, mock_conn):
        mock_aes.return_value = AES_VALUE
        mock_hsm().__enter__().priv.decrypt.return_value = ''
        Session.join = Mock()
        Session.join.side_effect = Session.join.side_effect = self.side_effect_join
        cursor = mock_conn().cursor().__enter__()
        # First setup the needed queues
        queueLimit = int(config['main']['queuelimit'])
        errorQueue = queue.Queue()
        # errorQueue = queue.Queue(queueLimit)
        receivedQueue = queue.Queue(queueLimit)
        SMIMEdecryptedQueue = queue.Queue(queueLimit)
        ECdecryptedQueue = queue.Queue(queueLimit)
        enrichedQueue = queue.Queue(queueLimit)
        validatedQueue = queue.Queue(queueLimit)
        writtenQueue = queue.Queue(queueLimit)

        # Now setup threads
        # Error(errorQueue, notifyErrorQueue, config=config),
        Get(errorQueue, receivedQueue, config=config)
        DecryptSMIME(receivedQueue, SMIMEdecryptedQueue, config=config)
        DecryptEC(SMIMEdecryptedQueue, ECdecryptedQueue, config=config)
        Validate(ECdecryptedQueue, validatedQueue, config=config),
        Enrich(validatedQueue, enrichedQueue, config=config),
        Write(enrichedQueue, writtenQueue, config=config),
        Notify(inQueues=(writtenQueue, ), config=config)
        time.sleep(1)
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in getter'):
            print(errorQueue.get(timeout=0).exception)
        # message id should be '1234'
        # self.assertEqual(newMessage.id, '1234')
        # message.bsn should be '000000024'
        # self.assertEqual(newMessage.bsn, b'000000024')
        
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
