from unittest import TestCase
import re

# TODO: These regexes are probably not the best way. Works for now.
# FIXME: Anything with at least 4 digits will be accepted!
day_or_month = r'((\d{1,2}[-/\\\.]?){0,2})'
year = r'(?P<year>\d{4})'
getyear = re.compile(day_or_month + year + day_or_month)


def transformArgs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['gba_geboortedatum']


def transform(birthdate):
    retDict = {}
    if isinstance(birthdate, bytes):
        birthdate = birthdate.decode()
    if not isinstance(birthdate, str):
        birthdate = str(birthdate)
    if match := getyear.match(birthdate):
        retDict['year_of_birth'] = int(match['year'])
    else:
        raise ValueError('Could not extract year from birthdate')
    return retDict


class Year_of_birthTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """
    def test_transform_no_args(self):
        """transform without arguments raises TypeError
        """
        with self.assertRaises(TypeError):
            transform()

    def test_correct(self):
        """transform two calls with valid input
        """
        self.assertEqual(transform(
            birthdate='12-01-2001'
            )['year_of_birth'], 2001)
        self.assertEqual(transform(
            '01011970'
            )['year_of_birth'], 1970)

    def test_bytes(self):
        """validate bytes format is accepted
        """
        self.assertEqual(transform(
            b'99\\99\\9090'
            )['year_of_birth'], 9090)

    def test_valueerror(self):
        """validate nan raises ValueError
        """
        with self.assertRaises(ValueError):
            transform('123pipo')
        with self.assertRaises(ValueError):
            transform('pipo123')

    def runTest(self):
        """Required, makes that every test is run"""
        pass
