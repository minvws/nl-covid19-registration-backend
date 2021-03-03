from unittest import TestCase


def transformargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['selection_criterion']


def transform(selection_criterion):
    try:
        selection_criterion = int(selection_criterion)
        if selection_criterion not in [1, 2, 3]:
            selection_criterion = None
    except ValueError:
        selection_criterion = None
    return {'selection_criterion': selection_criterion}


class SelectionCriterionValidateTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_transform_no_args(self):
        """transform without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_transform_correct(self):
        """transform valid number"""
        self.assertEqual(transform(b'1')['selection_criterion'], 1)
        self.assertEqual(transform(selection_criterion='3')['selection_criterion'], 3)

    def test_transform_incorrect(self):
        """validate two calls with numbers not in the list,
        should raise exception
        """
        self.assertEqual(transform('aap')['selection_criterion'], None)
