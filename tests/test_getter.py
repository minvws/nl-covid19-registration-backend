import os
import unittest
from unittest.mock import Mock
import socket
from threading import Thread
import queue
import requests
from http.server import BaseHTTPRequestHandler, HTTPServer

from app.harrie5.config import config
from app.harrie5.model import Vaccination
from app.harrie5.modules.get import Get
from app.harrie5.utils.api import HarrieSession


class MockServerRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/' + config['Vaccination']['api_get_random']:
            # Return a response with an HTTP 200 status.
            self.send_response(requests.codes.ok)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            with open('test.msg', 'r') as infile:
                self.wfile.write(infile.read().encode())
        elif self.path == '/' + config['Vaccination']['api_get_count']:
            self.send_response(requests.codes.ok)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(b'10')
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


class TestGet(unittest.TestCase):
    @unittest.skipIf(not os.path.isfile('test.msg'), "test.msg not found, cannot run test.")
    def setUp(self):
        self.errorQueue = queue.Queue()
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

    def test_get_message(self):
        HarrieSession.join = Mock()
        HarrieSession.join.side_effect = self.side_effect_join
        getter = Get(Vaccination, self.errorQueue)
        # Get decoded message from the out_queue
        try:
            newMessage = getter.out_queue.get(timeout=5)
        except queue.Empty:
            self.fail('No message on out_queue')
        # message id should be '1234'
        self.assertEqual(newMessage.uuid, '20e5b22f-81f9-4c1c-a3a1-634522a5fa6f')
        # rsa_decrypted should contain the decoded text
        # self.assertEqual(newMessage.rsa_decrypted[0], text)
        # Stop the thread
        # self.testQueue.put('stop')

    def tearDown(self):
        pass
