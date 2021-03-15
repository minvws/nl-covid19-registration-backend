from unittest import TestCase

from app.harrie5.plugins.big import validate, transform


class BIGTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_validate_too_short(self):
        self.assertFalse(validate('123'))

    def test_validate_non_numerics(self):
        self.assertFalse(validate('aap'))

    def test_validate_non_existing(self):
        self.assertFalse(validate('99999999999'))

    def test_big_transform(self):
        result = transform('89914839301')
        self.assertEqual('89914839301',
                         result['ArticleRegistration']['ArticleRegistrationExtApp'][0]['ArticleRegistrationNumber'])
        self.assertEqual('Schenkeveld', result['BirthSurname'])
        self.assertEqual('V', result['Gender'])

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
