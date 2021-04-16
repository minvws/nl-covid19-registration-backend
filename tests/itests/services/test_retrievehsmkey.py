import unittest

from codecs import encode
from os import urandom
from subprocess import call  # nosec: import-subprocess
from pkcs11.exceptions import NoSuchToken

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey, get_key_id_from_private_key
from app.harrie5.services.hsm.hardware_security_module import CannotDecryptException


class TestRetrievekey(unittest.TestCase):

    def setUp(self):
        self.randkey = encode(urandom(32), 'base64').strip().decode('ASCII')
        call(["python", "-m", "tools.create_hsm_key", self.randkey])  # nosec: subprocess_without_shell_equals_true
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
        expected_key = self.randkey
        keyid = get_key_id_from_private_key(expected_key)

        kid, key = self.rhk.retrieve_rawkey(key_id=keyid)

        self.assertEqual(kid, keyid)
        self.assertEqual(key, expected_key)

    def tearDown(self):
        call(["python", "-m", "tools.delete_hsm_key", self.randkey])  # nosec: subprocess_without_shell_equals_true
