from unittest import TestCase
from app.harrie5.plugins.bsn_test_data import bsn_range


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn']


def validate(bsn):
    if bsn in bsn_range:
        raise Exception('This is a test BSN')
    return True


class BsnIsNotTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_correct(self):
        """validate call with number not in the list is True"""
        self.assertTrue(validate('111222333'))

    def test_incorrect(self):
        """validate two calls with numbers in the list,
        should raise exception
        """
        with self.assertRaises(Exception):
            validate(bsn='799890911')
        with self.assertRaises(Exception):
            validate('000000012')
