from unittest import TestCase
import pytest

from app.harrie5.plugins.year_of_birth import transform


class YearOfBirthTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_transform_no_args(self):
        """transform without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_correct_bsn(self):
        """transform two calls with valid input"""
        self.assertEqual(transform(birthdate='12-01-2001', type_of_identification='bsn')['year_of_birth'], 2001)
        self.assertEqual(transform('01011970', type_of_identification='bsn')['year_of_birth'], 1970)

    def test_correct_zorgnummer(self):
        """transform two calls with valid input"""
        self.assertEqual(transform(birthdate='12-01-2001', type_of_identification='zorgnummer')['year_of_birth'], 2001)
        self.assertEqual(transform('01011970', type_of_identification='zorgnummer')['year_of_birth'], 1970)

    def test_correct_no_opt_in(self):
        """transform two calls with valid input"""
        self.assertEqual(transform(birthdate=None, type_of_identification='no-opt-in')['year_of_birth'], None)
        self.assertEqual(transform('01011970', type_of_identification='no-opt-in')['year_of_birth'], 1970)

    # TODO: Fix and add bescas testcases. Bescas: 2010 is valid input, output is 2010. But is also optional.
    @pytest.mark.skip(reason="bescas year of birth transform is still to be defined.")
    def test_correct_bescas(self):
        """transform two calls with valid input"""
        self.assertEqual(transform(birthdate=None, type_of_identification='bescas')['year_of_birth'], None)
        self.assertEqual(transform('01011970', type_of_identification='bescas')['year_of_birth'], 1970)

    def test_bytes(self):
        """validate bytes format is accepted"""
        self.assertEqual(transform(b'99\\99\\9090', type_of_identification='bsn')['year_of_birth'], 9090)

    def test_valueerror(self):
        """validate nan raises ValueError"""
        with self.assertRaises(ValueError):
            transform('123pipo', type_of_identification='bsn')
        with self.assertRaises(ValueError):
            transform('pipo123', type_of_identification='bsn')

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
