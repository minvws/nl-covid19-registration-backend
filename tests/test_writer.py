import unittest
from unittest.mock import patch
import queue
import time
import psycopg2  # pylint: disable=unused-import #noqa: F401

from app.harrie5.model import Vaccination
from app.harrie5.modules.write import WriteVaccinations
from app.harrie5.modules.error import Error

from tests.utils.regexmatcher import RegexMatcher


class TestWrite(unittest.TestCase):
    test_queue = None
    error_queue = None

    def setUp(self):
        pass

    @patch('psycopg2.connect')
    def test_write_message(self, mock_conn):
        cursor = mock_conn().cursor().__enter__()
        self.test_queue = queue.Queue()
        self.error_queue = Error().in_queue
        # Create a message
        message = Vaccination('1', '', self.error_queue)
        # TODO: all fields need to exist!
        message.ec_decrypted = {'note': b'Some text'}
        # Put message on the queue
        # Check DB was written
        self.test_queue.put(message)
        WriteVaccinations(Vaccination, self.test_queue)
        time.sleep(1)
        if message.error:
            print(message.exception)
        cursor.execute.assert_called_once()
        self.assertTrue(cursor.execute.call_args[0][0] == RegexMatcher(r'^insert'), 'Expected an insert on cursor')
        self.assertFalse(
            cursor.execute.call_args[0][0] == RegexMatcher(r'^insert into errors '),
            'Detected an insert on errors table',
        )
        mock_conn().commit.assert_called()
        # message id should be '1234'
        # self.assertEqual(newMessage.id, '1234')
        # rsa_decrypted should contain the decoded text
        # self.assertEqual(newMessage.rsa_decrypted[0], text)
        # Stop the thread
        # self.testQueue.put('stop')

    def tearDown(self):
        pass
