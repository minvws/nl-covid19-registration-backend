from unittest import TestCase
from datetime import datetime, timedelta

import pytest
# TODO: Transform to unittest, move this test to the itests folder running with other mocking services.
pytest.skip(msg="This is currently tested in the wrong location. TODO!", allow_module_level=True)

from app.harrie5.config import config # pylint: disable=wrong-import-position
from app.harrie5.plugins.vaccination_lot import validate # pylint: disable=wrong-import-position


class VaccinationLotTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        with open('harrie5.conf', 'r') as conf:
            config.read_file(conf)

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_validate_lotnumbers_correct_date(self):
        """validate with correct lot number"""
        self.assertTrue(validate('2021-01-18', 'EJ6795'))
        self.assertTrue(validate('2021-01-18', '6795'))
        self.assertTrue(validate('2021-01-18', 'Pfizer-BioNTech EJ6795'))
        self.assertTrue(validate('2021-01-18', 'moderna 300042698'))
        self.assertTrue(validate('2021-01-18', 'EMO0477'))  # EM0477
        self.assertTrue(validate('2021-01-18', 'EMO477'))  # EM0477

        # Assert ValueError:
        with self.assertRaises(ValueError):
            validate('2021-01-18', 'EMOU77')  # EM0477

    def test_validate_lotnumbers_before_vaccination_date(self):
        with self.assertRaises(Exception):
            validate('2020-01-18', 'EJ6795')

    def test_validate_lotnumbers_tomorrow_date(self):
        with self.assertRaises(Exception):
            validate((datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'), 'EJ6795')

    def test_validate_lotnumbers_after_delivery(self):
        with self.assertRaises(Exception):
            validate('2021-01-08', 'EJ6788')

    # To-do: inject mock data into the _plugin object and run validate with different dates for the mock lot number
