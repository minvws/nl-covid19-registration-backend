from unittest import TestCase

from app.harrie5.plugins.selection_criterion import transform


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
