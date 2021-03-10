from unittest import TestCase
from app.harrie5.plugins.bsn_test_data import bsn_range


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn', 'type']


def validate(bsn, type_of_identification):
    if type_of_identification == "bsn":
        if bsn not in bsn_range:
            raise Exception('This is NOT a test BSN')
    return True


class BsnIsTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_correct(self):
        """validate call with number in the list is True"""
        self.assertTrue(validate('799890911', 'bsn'))

    def test_not_identified_by_bsn(self):
        """validate call with type other than bsn is True"""
        self.assertTrue(validate('111222333', 'no-opt-in'))

    def test_incorrect(self):
        """validate two calls with numbers not in the list,
        should raise exception
        """
        with self.assertRaises(Exception):
            validate('111222333', 'bsn')
        with self.assertRaises(Exception):
            validate('123456782', 'bsn')
