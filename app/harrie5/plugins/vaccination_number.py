from unittest import TestCase


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['date_of_vaccination', 'vaccination_number']


def transform(date_of_vaccination, vaccination_number):
    ret_dict = {'first_vaccination': None, 'second_vaccination': None}
    try:
        vacc_num = int(vaccination_number)
        if vacc_num == 1:
            ret_dict['first_vaccination'] = date_of_vaccination
        elif vacc_num == 2:
            ret_dict['second_vaccination'] = date_of_vaccination
        else:
            raise ValueError
        return ret_dict
    except ValueError as error:
        raise ValueError('Vaccination number is not 1 or 2') from error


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
            transform('pipo', 3)

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
