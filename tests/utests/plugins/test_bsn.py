import unittest
from unittest import TestCase

from app.harrie5.plugins.bsn import validate


class BsnTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_bsn_fail(self):
        with self.assertRaises(Exception):
            validate('123', 'Test_Geslachtsnaam', '2000')  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_someone_else(self):
        with self.assertRaises(Exception):
            validate('123456782', 'Deze Niet', '2000')  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_different_year(self):
        with self.assertRaises(Exception):
            validate('123456782', 'Test_Geslachtsnaam', '1980')  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_close_by_name(self):
        self.assertTrue(validate('123456782', 'Test_Geslachtsnamen', '2000', 'bsn'))

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_good(self):
        self.assertTrue(validate('123456782', 'Test_Geslachtsnaam', '2000', 'bsn'))

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
