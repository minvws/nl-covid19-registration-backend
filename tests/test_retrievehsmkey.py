import unittest

from pkcs11.exceptions import NoSuchToken

from app.harrie5.services.retrievehsmkey import RetrieveHSMKey

#  TODO: This is currently more an intergration test rather than a unittest.


class TestRetrievekey(unittest.TestCase):

    def test_rawkey_from_nonexist_file(self):
        filename = ""
        with self.assertRaises(Exception):
            RetrieveHSMKey.get_instance().rawkey_from_file(filename)

    def test_rawkey_from_file(self):
        filename = "ec_priv_key_file"
        _ = RetrieveHSMKey.get_instance().rawkey_from_file(filename)

    def test_rawkey_no_params(self):
        with self.assertRaises(Exception):
            RetrieveHSMKey.get_instance().retrieve_rawkey()

    def test_rawkey_keyid_nonexistent(self):
        with self.assertRaises(NoSuchToken):
            RetrieveHSMKey.get_instance().retrieve_rawkey(key_id='boo')

    def test_retrieve_key(self):
        expected_key = 'key1'
        keyid = RetrieveHSMKey.get_instance()._compute_key_id(expected_key)
        kid, key = RetrieveHSMKey.get_instance().retrieve_rawkey(key_id=keyid)
        self.assertEqual(kid, keyid)
        self.assertEqual(key, expected_key)
