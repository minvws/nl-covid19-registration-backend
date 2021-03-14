from unittest import TestCase
import pytest
# TODO: Transform to unittest, move this test to the itests folder running with other mocking services.
pytest.skip(msg="This is currently tested in the wrong location. TODO!",allow_module_level=True)

from app.harrie5.config import config # pylint: disable=wrong-import-position
from app.harrie5.plugins.get_big_number import transform # pylint: disable=wrong-import-position

MEMORYTABLE = None


class GetBigNumberTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        with open('harrie5.conf', 'r') as conf:
            config.read_file(conf)

        self.bsn_big_table = {
            '1234567890': '89914839301',
            '9876543210': '89914839301',
        }

        global MEMORYTABLE
        MEMORYTABLE = self.bsn_big_table

    def test_validate_too_short(self):
        bsn_too_short = '4353'
        res = transform(bsn_too_short)
        self.assertEqual(res['big_nummer'], '')

    def test_validate_non_numerics(self):
        bsn_non_numerics = '435A'
        res = transform(bsn_non_numerics)
        self.assertEqual(res['big_nummer'], '')

    def test_validate_non_existing(self):
        bsn_non_existing = '567894321'
        res = transform(bsn_non_existing)
        self.assertEqual(res['big_nummer'], '')

    def test_bsn_to_big_number_transform(self):
        fake_bsn = list(self.bsn_big_table.keys())[0]
        actual_big = self.bsn_big_table[fake_bsn]

        res = transform(fake_bsn)
        self.assertEqual(res['big_nummer'], actual_big)

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
