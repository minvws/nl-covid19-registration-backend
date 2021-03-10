from unittest import TestCase
import re

# TODO: These regexes are probably not the best way. Works for now.
# FIXME: Anything with at least 4 digits will be accepted!
DAY_OR_MONTH = r'((\d{1,2}[-/\\\.]?){0,2})'
YEAR = r'(?P<year>\d{4})'
getyear = re.compile(DAY_OR_MONTH + YEAR + DAY_OR_MONTH)


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['date_of_birth', 'type']


def transform(birthdate, type_of_identification):
    ret_dict = {}
    if isinstance(birthdate, bytes):
        birthdate = birthdate.decode()
    if not isinstance(birthdate, str):
        birthdate = str(birthdate)
    if match := getyear.match(birthdate):
        ret_dict['year_of_birth'] = int(match['year'])
        print("BIRTHDATE '{}' gives {}".format(birthdate, int(match['year'])))
    elif type_of_identification == "no-opt-in":
        ret_dict['year_of_birth'] = None
        print("BIRTHDATE '{}' gives ERROR!!".format(birthdate))
    else:
        raise ValueError('Year of Birth: Could not extract year from birthdate.')
    return ret_dict


class YearOfBirthTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_transform_no_args(self):
        """transform without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_correct(self):
        """transform two calls with valid input"""
        self.assertEqual(transform('12-01-2001', 'bsn')['year_of_birth'], 2001)
        self.assertEqual(transform('01011970', 'bsn')['year_of_birth'], 1970)

    def test_bytes(self):
        """validate bytes format is accepted"""
        self.assertEqual(transform(b'99\\99\\9090', 'bsn')['year_of_birth'], 9090)

    def test_valueerror(self):
        """validate nan raises ValueError"""
        with self.assertRaises(ValueError):
            transform('123pipo', 'bsn')
        with self.assertRaises(ValueError):
            transform('pipo123', 'bsn')

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
