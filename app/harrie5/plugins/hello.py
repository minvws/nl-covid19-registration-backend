from unittest import TestCase


def validateArgs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    :return: fieldnames
    :rtype: list
    """
    return []


def validate(*args, **kwargs):
    """Validate args and/or kwargs
    :return: True if valid, False otherwise
    :rtype: Boolean
    """
    if 'name' in kwargs:
        return 'Hello {}!'.format(kwargs['name'])
    else:
        return 'Hello world!'


class HelloTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """
    def test_hello_no_args(self):
        """validate without arguments returns "Hello world!"
        """
        self.assertEqual(validate(), 'Hello world!')

    def test_hello_with_name(self):
        """validate without arguments returns "Hello world!"
        """
        self.assertEqual(validate(name='Pipo'), 'Hello Pipo!')

    def runTest(self):
        """Required, makes that every test is run"""
        pass
