import unittest
from unittest.mock import patch
import queue
import time
import psycopg2  # noqa: F401

from app.harrie5.modules import Write
from app.harrie5.modules import Error
from app.harrie5.model import Message

from tests.utils import RegexMatcher

import tests.__init__ as __init__
config = __init__.config


class TestWrite(unittest.TestCase):

    def setUp(self):
        pass

    @patch('psycopg2.connect')
    def test_write_message(self, mock_conn):
        cursor = mock_conn().cursor().__enter__()
        self.testQueue = queue.Queue()
        self.errorQueue = Error(config=config).inQueue
        # Create a message
        message = Message('1', '', self.errorQueue)
        # TODO: all fields need to exist!
        message.ec_decrypted = {'note': b'Some text'}
        # Put message on the queue
        # Check DB was written
        self.testQueue.put(message)
        Write(self.testQueue, config=config)
        time.sleep(1)
        if message.error:
            print(message.exception)
        cursor.execute.assert_called_once()
        self.assertTrue(
            cursor.execute.call_args[0][0] == RegexMatcher(r'^insert'),
            'Expected an insert on cursor')
        self.assertFalse(
            cursor.execute.call_args[0][0] ==
            RegexMatcher(r'^insert into errors '),
            'Detected an insert on errors table')
        mock_conn().commit.assert_called()
        # message id should be '1234'
        # self.assertEqual(newMessage.id, '1234')
        # rsa_decrypted should contain the decoded text
        # self.assertEqual(newMessage.rsa_decrypted[0], text)
        # Stop the thread
        # self.testQueue.put('stop')

    def tearDown(self):
        pass
