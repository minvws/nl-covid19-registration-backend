"""
This module implements the BIG (Beroepen in de Individuele Gezondheidszorg) validation and enrichment functionality.

Validation calls the BIG service. That service checks the given BIG number and throws an exception
if that number does not comply. If no information is retrieves, the validation is also false.

Transform retrieves the data that is registered at the BIG register and returns a dict. Transform writes an error
and returns an empty dict when no information can be retrieved.
"""

from unittest import TestCase
import logging
from typing import Any, Dict

from app.harrie5.config import config
from app.harrie5.services.big import BIGOphalenService

_BIG_SERVICE = BIGOphalenService()
_EMPTY_DICT = dict()


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['big_nummer']


def transformargs():
    """
    Returns a list of arguments that must be passed to transform.
    This ensures that this module only receives the data that is required for
    this transformation and nothing else.
    """
    return ["big_nummer"]


def validate(big_nummer: str) -> bool:
    """
    Checks if the given BIG number complies and exists.
    """
    try:
        big_info = _BIG_SERVICE.retrieve(big_nummer)
    except ValueError:
        return False

    return big_info is not None


def transform(big_nummer: str) -> Dict[str, Any]:

    try:
        big_info = _BIG_SERVICE.retrieve(big_nummer)
    except Exception:  # pylint: disable=broad-except
        logging.error("failed to retrieve big registration for number %s", big_nummer)
        return _EMPTY_DICT

    if big_info is None:
        logging.error("no big registration for number %s", big_nummer)
        return _EMPTY_DICT

    return big_info


class BIGTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        with open('harrie5.conf', 'r') as conf:
            config.read_file(conf)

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
