import unittest

from pkcs11.exceptions import NoSuchToken

from app.harrie5.services.hsm import RetrieveHSMKey
from tools.create_hsm_key import create_hsm_dbkey
from tools.delete_hsm_key import delete_hsm_dbkey


class TestRetrievekey(unittest.TestCase):

    def setUp(self):
        create_hsm_dbkey('key1', debug=False)

    def test_rawkey_from_nonexist_file(self):
        filename = ""
        with self.assertRaises(Exception):
            RetrieveHSMKey.get_instance().rawkey_from_file(filename)

    def test_rawkey_no_params(self):
        with self.assertRaises(Exception):
            RetrieveHSMKey.get_instance().retrieve_rawkey()

    def test_rawkey_keyid_nonexistent(self):
        with self.assertRaises(NoSuchToken):
            RetrieveHSMKey.get_instance().retrieve_rawkey(key_id='hi')

    def test_retrieve_key(self):
        expected_key = 'key1'
        keyid = RetrieveHSMKey.get_instance()._compute_key_id(expected_key)
        kid, key = RetrieveHSMKey.get_instance().retrieve_rawkey(key_id=keyid)
        self.assertEqual(kid, keyid)
        self.assertEqual(key, expected_key)

    def tearDown(self):
        delete_hsm_dbkey('key1', debug=False)
