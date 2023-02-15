from unittest import TestCase

from app.harrie5.plugins.hello import validate


class HelloTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_hello_no_args(self):
        """validate without arguments returns "Hello world!" """
        self.assertEqual(validate(), 'Hello world!')

    def test_hello_with_name(self):
        """validate without arguments returns "Hello world!" """
        self.assertEqual(validate(name='Pipo'), 'Hello Pipo!')

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
