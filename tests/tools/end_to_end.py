#

import unittest
from unittest.mock import patch, Mock
import queue
import time
import json
import requests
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


class TestEndToEnd(unittest.TestCase):

    def setUp(self):
        pass

    @patch('psycopg2.connect')
    def test_get_message(self, mock_aes, mock_sess, mock_conn):
        mock_aes.return_value = AES_VALUE
        mock_sess().__enter__().priv.decrypt.return_value = ''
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

if __name__ == '__main__':
    main()