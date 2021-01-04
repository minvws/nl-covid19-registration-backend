from unittest import TestCase
import re

regex_digits = re.compile(r'\d+$')


def validateArgs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn']


def validate(bsn):
    if isinstance(bsn, bytes):
        bsn = bsn.decode()
    # Turn bsn into a rightformatted number with prefix zero's
    bsn = '{0!s:>09}'.format(bsn)
    if regex_digits.match(bsn) is None:
        # BSN should be all digits
        raise ValueError('BSN should only contain digits')
    if len(bsn) > 9:
        # BSN should be 9 digits long
        raise ValueError('BSN is too long')
    # multiply each digit except the last with its reversed index
    tot = sum(
        [
            int(dec) * mul
            for dec, mul
            in zip(bsn, range(9, 1, -1))
        ]
    )
    # Add the last digit * -1
    tot += int(bsn[8])*-1
    # result should be divisable by eleven
    return tot % 11 == 0


class BsnTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """
    def test_bsn_no_args(self):
        """validate without arguments raises TypeError
        """
        with self.assertRaises(TypeError):
            validate()

    def test_bsn_correct(self):
        """validate two calls with valid BSN numbers
        """
        self.assertTrue(validate(bsn='111222333'))
        self.assertTrue(validate('123456782'))

    def test_bsn_bytes(self):
        """validate bytes format is accepted
        """
        self.assertTrue(validate(b'999998614'))

    def test_bsn_nan(self):
        """validate nan raises ValueError
        """
        with self.assertRaises(ValueError):
            validate('12345pipo')

    def test_bsn_length_correct(self):
        """validate BSN 334 is correct
        """
        self.assertTrue(validate('334'))

    def test_bsn_length_incorrect(self):
        """validate more than 9 digits raises ValueError
        """
        with self.assertRaises(ValueError):
            validate('1234567820')

    def runTest(self):
        """Required, makes that every test is run"""
        pass
