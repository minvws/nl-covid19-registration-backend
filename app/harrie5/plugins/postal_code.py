from unittest import TestCase
import re

# Test your regex at: https://regex101.com/
getdigits = re.compile(r'(?P<digits>[1-9][0-9]{3}) *?[A-Za-z]{2}')


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['postal_code']


def transform(postal_code):
    ret_dict = {'postal_code_digits': None}
    if len(postal_code) != 0:
        if isinstance(postal_code, bytes):
            postal_code = postal_code.decode()
        if match := getdigits.match(postal_code):
            ret_dict['postal_code_digits'] = int(match['digits'])
        else:
            raise ValueError('Postal Code: could not extract digits from postal code.')
    return ret_dict


class PostalCodeTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_transform_no_args(self):
        """transform without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_postalcode_correct(self):
        """transform two calls with valid postalcodes"""
        self.assertEqual(transform(postal_code='1000 AA')['postal_code_digits'], 1000)
        self.assertEqual(transform('9999 ZZ')['postal_code_digits'], 9999)
        # missing a space between numbers and letters, was already supported but not tested
        self.assertEqual(transform('9999ZZ')['postal_code_digits'], 9999)
        # double spaces can easily happen if somebody is typing quickly and those might be hard to see
        self.assertEqual(transform('1234    ZZ')['postal_code_digits'], 1234)

    def test_postalcode_bytes(self):
        """validate bytes format is accepted"""
        self.assertEqual(transform(b'9090ZX')['postal_code_digits'], 9090)

    def test_postalcode_nan(self):
        """validate nan raises ValueError"""
        with self.assertRaises(ValueError):
            transform('12345pipo')
        with self.assertRaises(ValueError):
            transform('0235 PC')
        with self.assertRaises(ValueError):
            transform('235 PC')

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
