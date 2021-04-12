import unittest

from pkcs11.exceptions import NoSuchToken

from app.harrie5.services.hsm import RetrieveHSMKey
from app.harrie5.services.hsm.hardware_security_module import CannotDecryptException
from tools.create_hsm_key import create_hsm_dbkey
from tools.delete_hsm_key import delete_hsm_dbkey


class TestRetrievekey(unittest.TestCase):

    def setUp(self):
        create_hsm_dbkey('key1', debug=False)
        self.rhk = RetrieveHSMKey()

    def test_rawkey_from_nonexist_file(self):
        filename = ""
        with self.assertRaises(Exception):
            self.rhk.rawkey_from_file(filename)

    def test_rawkey_no_params(self):
        with self.assertRaises(Exception):
            self.rhk.retrieve_rawkey()

    def test_rawkey_keyid_nonexistent(self):
        with self.assertRaises(CannotDecryptException):
            try:
                self.rhk.retrieve_rawkey(key_id='hi')
            except CannotDecryptException as error:
                # We want to be sure this exception was caused by NoSuchToken
                # (it could not find the key with key_id 'hi') rather then some other reason
                if isinstance(error.__cause__, NoSuchToken):
                    raise
                raise Exception("This error was raised for the wrong reason") from error

    def test_retrieve_key(self):
        expected_key = 'key1'
        keyid = self.rhk._compute_key_id(expected_key)  # pylint:disable=protected-access
        kid, key = self.rhk.retrieve_rawkey(key_id=keyid)
        self.assertEqual(kid, keyid)
        self.assertEqual(key, expected_key)

    def tearDown(self):
        delete_hsm_dbkey('key1', debug=False)
