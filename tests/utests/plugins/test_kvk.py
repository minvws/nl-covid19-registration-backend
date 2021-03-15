from unittest import TestCase
import pytest
# TODO: Transform to unittest, move this test to the itests folder running with other mocking services.
pytest.skip(msg="This is currently tested in the wrong location. TODO!",allow_module_level=True)

from app.harrie5.config import config # pylint: disable=wrong-import-position
from app.harrie5.plugins.kvk import transform, validate # pylint: disable=wrong-import-position


class KvKTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        config.read("harrie5.conf")

    def test_validate_too_short(self):
        self.assertFalse(validate("123"))

    def test_validate_non_numerics(self):
        self.assertFalse(validate("aap"))

    def test_validate_non_existing(self):
        self.assertIsNone(validate("99999999"))

    def test_updating(self):
        result = transform("12345678")   # pylint: disable=no-value-for-parameter
        self.assertEqual("12345678", result["kvkNumber"])

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
