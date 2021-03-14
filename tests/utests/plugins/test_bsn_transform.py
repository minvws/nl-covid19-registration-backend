import unittest
from unittest import TestCase

from dataclasses import asdict
from app.harrie5.plugins.bsn_transform import transform, _EMPTY_RECORD, ReturnRecord


class BsnTransformTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_bsn_fail(self):
        self.assertDictEqual(asdict(_EMPTY_RECORD),
                             transform('123', {'bsn': True}, type_of_identification='bsn', year_of_birth=2000))

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_good(self):
        totest = transform('123456782', {'bsn': True}, type_of_identification='bsn', year_of_birth=2000)
        self.assertDictEqual(
            asdict(
                ReturnRecord(
                    gender='m',
                    year_of_birth=2000,
                    postal_code_digits=1234,
                    city='Test_Woonplaatsnaam',
                    region='Test_Gemeente van inschrijving',
                )
            ),
            totest,
        )

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
