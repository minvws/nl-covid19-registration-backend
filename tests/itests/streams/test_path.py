import os
import unittest
from unittest.mock import patch, Mock
import socket
from threading import Thread
import queue
from http.server import BaseHTTPRequestHandler, HTTPServer
from base64 import b64decode
import logging

import requests
from Crypto.Cipher import AES  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.

from app.harrie5.models.vaccination import Vaccination

from app.harrie5.config import config

# from app.harrie5.modules import Error
from app.harrie5.modules.get import Get
from app.harrie5.utils.api import HarrieSession
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.notify import Notify
from app.harrie5.modules.write import WriteVaccinations

from ...utils.regexmatcher import RegexMatcher


AESKEY = b'kZXbqaiNff2SGmal+FmHbzDHg22nZm8VM5PSiVZgk98='
IV = b'7kO9C18UtW7v1kQqqsy1bg=='
AES_VALUE = AES.new(b64decode(AESKEY), AES.MODE_CBC, b64decode(IV))
logging.basicConfig(level=getattr(logging, config['main']['loglevel']), format=config['main']['logformat'])
logging.getLogger("zeep").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)


class MockServerRequestHandler(BaseHTTPRequestHandler):
    # pylint: disable=invalid-name
    def do_GET(self):
        # Return a response with an HTTP 200 status.
        if self.path == '/' + config['Vaccination']['api_get_random']:
            # Return a response with an HTTP 200 status.
            self.send_response(requests.codes.ok)  # pylint: disable=no-member
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            with open('test.msg', 'r') as infile:
                self.wfile.write(infile.read().encode())
        elif self.path == '/' + config['Vaccination']['api_get_count']:
            self.send_response(requests.codes.ok)  # pylint: disable=no-member
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(b'0')
        else:
            # Return a response with an HTTP 404 status.
            self.send_response(requests.codes.not_found)  # pylint: disable=no-member
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()

    def log_message(self, *args):
        """SILENCE!"""
        return


def get_free_port():
    sock = socket.socket(socket.AF_INET, type=socket.SOCK_STREAM)  # pylint: disable="no-member"
    sock.bind(('localhost', 0))
    _, port = sock.getsockname()
    sock.close()
    return port


# TODO: rename to VaccinationMessagePath
# TODO: Use harrie4 mock
class TestPath(unittest.TestCase):
    @unittest.skipIf(not os.path.isfile('test.msg'), "test.msg not found, cannot run test.")
    def setUp(self):
        with open('harrie5.conf', 'r') as file:
            config.read_file(file)

        # Configure mock server.
        self.mock_server_port = get_free_port()
        self.mock_url = 'http://localhost:{}'.format(self.mock_server_port)
        self.mock_server = HTTPServer(('localhost', self.mock_server_port), MockServerRequestHandler)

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
    def test_get_message(self, mock_aes, mock_hsm, mock_conn, wait):
        mock_aes.return_value = AES_VALUE
        mock_hsm().__enter__().priv.decrypt.return_value = ''
        HarrieSession.join = Mock()
        HarrieSession.join.side_effect = HarrieSession.join.side_effect = self.side_effect_join
        cursor = mock_conn().cursor().__enter__()
        # First setup the needed queues
        queue_limit = int(config['main']['queuelimit'])
        error_queue = queue.Queue()
        # error_queue = queue.Queue(queue_limit)
        received_queue = queue.Queue(queue_limit)
        smime_decrypted_queue = queue.Queue(queue_limit)
        ec_decrypted_queue = queue.Queue(queue_limit)
        enriched_queue = queue.Queue(queue_limit)
        validated_queue = queue.Queue(queue_limit)
        written_queue = queue.Queue(queue_limit)

        # Now setup threads
        # Error(error_queue, notifyErrorQueue),
        Get(Vaccination, error_queue, received_queue)
        DecryptSMIME(received_queue, smime_decrypted_queue)
        DecryptEC(Vaccination, smime_decrypted_queue, ec_decrypted_queue)
        Validate(Vaccination, ec_decrypted_queue, validated_queue)
        Enrich(Vaccination, validated_queue, enriched_queue)
        WriteVaccinations(Vaccination, enriched_queue, written_queue)
        Notify(Vaccination, in_queues=(written_queue,))
        wait()
        # errorQeuue should be empty
        with self.assertRaises(queue.Empty, msg='Error in getter'):
            print(error_queue.get(timeout=0).exception)
        # message id should be '1234'
        # self.assertEqual(newMessage.id, '1234')
        # message.bsn should be '000000024'
        # self.assertEqual(newMessage.bsn, b'000000024')

        cursor.execute.assert_called()
        self.assertTrue(cursor.execute.call_args[0][0] == RegexMatcher(r'^insert'), 'Expected an insert on cursor')
        self.assertFalse(
            cursor.execute.call_args[0][0] == RegexMatcher(r'^insert into errors '),
            'Detected an insert on errors table',
        )

    def tearDown(self):
        pass
