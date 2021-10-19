from unittest import TestCase

from app.harrie5.plugins.vaccination_number import transform


class VaccinationNumberTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_transform_no_args(self):
        """transform without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_correct(self):
        """transform two calls with valid input"""
        # Call with keyword args
        result = transform(date_of_vaccination='12-01-2001', vaccination_number=1)
        self.assertEqual(result['first_vaccination'], '12-01-2001')
        # Call withour keyword args
        result = transform('01011970', '2')
        self.assertEqual(result['second_vaccination'], '01011970')

    def test_valueerror(self):
        """validate nan raises ValueError"""
        with self.assertRaises(ValueError):
            transform('pipo', 'clown')
        with self.assertRaises(ValueError):
            transform('pipo', 0)

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
