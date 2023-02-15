import unittest
from unittest.mock import Mock

import os
import socket
import queue
import uuid
import logging

from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests
import pytest

from app.harrie5.config import config
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.models.apijsonget import ApiJsonGet
from app.harrie5.modules.get import Get, SimpleGet
from app.harrie5.utils.api import HarrieSession


class MockServerRequestHandler(BaseHTTPRequestHandler):

    # pylint: disable=invalid-name
    def do_GET(self):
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
            self.wfile.write(b'10')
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


class TestGet(unittest.TestCase):
    @unittest.skipIf(not os.path.isfile('test.msg'), "test.msg not found, cannot run test.")
    def setUp(self):
        self.error_queue = queue.Queue()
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
        out_queue = queue.Queue()

        Get(Vaccination, self.error_queue, out_queue)
        # Get decoded message from the out_queue
        try:
            new_message = out_queue.get(timeout=5)
        except queue.Empty:
            self.fail('No message on out_queue')
        # message id should be '1234'
        self.assertEqual(new_message.uuid, '20e5b22f-81f9-4c1c-a3a1-634522a5fa6f')
        # rsa_decrypted should contain the decoded text
        # self.assertEqual(new_message.rsa_decrypted[0], text)
        # Stop the thread
        # self.testQueue.put('stop')

    def tearDown(self):
        pass


@pytest.fixture(autouse=True)
def patch_session(harrie4_session, mocker):
    mocker.patch('app.harrie5.modules.get.HarrieSession', harrie4_session)


def test_simple_get_404(mocker, wait):
    mocker.patch.object(ApiJsonGet, 'get_endpoint', '/response_code/404')
    thread = SimpleGet(ApiJsonGet, queue.Queue(), queue.Queue())
    thread.wake()
    wait()
    assert thread.is_alive()
    thread.stop()
    thread.wake()


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_simple_get_exception(mocker, wait):
    mocker.patch.object(ApiJsonGet, 'get_endpoint', '/response_code/500')
    thread = SimpleGet(ApiJsonGet, queue.Queue(), queue.Queue())
    thread.wake()
    wait()
    assert not thread.is_alive()


def test_simple_get_data(mocker, wait):
    uid = str(uuid.uuid4())
    mocker.patch.object(ApiJsonGet, 'get_endpoint', '/echo?key=id&value=' + uid)
    error_queue = queue.Queue()
    out_queue = queue.Queue()
    thread = SimpleGet(ApiJsonGet, error_queue, out_queue)
    thread.wake()
    wait()
    assert thread.is_alive()
    msg = out_queue.get(1, 1)
    assert msg.uuid == uid
    assert msg.error_queue == error_queue
    thread.stop()
    thread.wake()


def test_simple_get_no_data(mocker, caplog, wait):
    caplog.set_level(logging.DEBUG)
    mocker.patch('app.harrie5.modules.get.HarrieSession.request', return_value={})
    thread = SimpleGet(ApiJsonGet, queue.Queue(), queue.Queue())
    thread.wake()
    wait()
    assert thread.is_alive()
    assert "idle" in caplog.text
    thread.stop()
    thread.wake()


def test_simple_get_error_data(mocker, wait):
    uid = str(uuid.uuid4())
    mocker.patch.object(ApiJsonGet, 'get_endpoint', '/echo?key=id&value=' + uid)
    mocker.patch.object(ApiJsonGet, 'error', True)
    out_queue = queue.Queue()
    thread = SimpleGet(ApiJsonGet, queue.Queue(), out_queue)
    thread.wake()
    wait()
    assert thread.is_alive()
    with pytest.raises(queue.Empty):
        out_queue.get(timeout=0.5)
    thread.stop()
    thread.wake()
