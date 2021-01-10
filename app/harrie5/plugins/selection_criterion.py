from unittest import TestCase


def validateArgs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['selection_criterion']


def validate(selection_criterion):
    try:
        if int(selection_criterion) not in [1, 2, 3]:
            raise IndexError('Selection criterion out of bounds')
    except ValueError:
        raise ValueError('Selection criterion is not a number')
    return True


def transformArgs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['selection_criterion']


def transform(selection_criterion):
    return {'selection_criterion': int(selection_criterion)}


class Selection_criterion_validateTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """
    def test_validate_no_args(self):
        """validate without arguments raises TypeError
        """
        with self.assertRaises(TypeError):
            validate()

    def test_validate_correct(self):
        """validate call with number in the list is True
        """
        self.assertTrue(validate('2'))

    def test_validate_incorrect(self):
        """validate two calls with numbers not in the list,
        should raise exception
        """
        with self.assertRaises(IndexError):
            validate(selection_criterion='4')
        with self.assertRaises(ValueError):
            validate('aap')

    def test_transform_no_args(self):
        """transform without arguments raises TypeError
        """
        with self.assertRaises(TypeError):
            transform()

    def test_transform_correct(self):
        """transform valid number
        """
        self.assertEqual(transform(b'1'), 1)

    def test_transform_incorrect(self):
        """validate two calls with numbers not in the list,
        should raise exception
        """
        with self.assertRaises(ValueError):
            transform(selection_criterion='aap')
