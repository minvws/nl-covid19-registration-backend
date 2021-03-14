from unittest import TestCase
from app.harrie5.plugins.bsn_is_test import validate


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

    def test_correct_no_opt_in(self):
        """validate call with number in the list is True"""
        self.assertTrue(validate(None, 'no-opt-in'))

    def test_correct_bescas(self):
        """validate call with number in the list is True"""
        self.assertTrue(validate(None, 'bescas'))

    def test_incorrect(self):
        """validate two calls with numbers not in the list,
        should raise exception
        """
        with self.assertRaises(Exception):
            validate(bsn='111222333', type_of_identification='bsn')
        with self.assertRaises(Exception):
            validate('123456782', type_of_identification='bsn')
