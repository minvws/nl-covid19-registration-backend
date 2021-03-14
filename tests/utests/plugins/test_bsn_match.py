from unittest import TestCase

from app.harrie5.plugins.bsn_match import validate


class BsnMatchTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_correct(self):
        """validate two calls with equal args"""
        self.assertTrue(validate(bsn='111222333', bsn_required='111222333'))
        self.assertTrue(validate('123456782', '123456782'))

    def test_incorrect(self):
        """validate not equal args will raise exception"""
        with self.assertRaises(Exception):
            validate('123456782', '111222333')
