"""
This module implements the Kamer van Koophandel (Chamber of Commerce) validation and enrichment functionality.

Validation calls the KvK retrieve service. That service checks the given KvK number and throws an exception
if that number does not comply. If no information is retrieved, the validation is also False.

Transform retrieves the KvK information and returns the (complex) Dict. Transform writes an error and returns an
empty dict when no information can be retrieved.
"""

from unittest import TestCase
import logging
from typing import Any, Dict

from app.harrie5.config import config

# from app.harrie5.services.kvk import KvKOphalenInschrijvingService

_KVK_SERVICE = None  # KvKOphalenInschrijvingService()
_EMPTY_DICT = dict()


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['organisations[].kvk_info.kvkNumber']


def transformargs():
    """
    Returns a list of arguments that must be passed to transform.
    This ensures that this module only receives the data that is required for
    this transformation and nothing else.
    """
    return ["organisations[].kvk_info"]


def validate(kvk_nummer: str) -> bool:
    """
    Checks if the given KvK number complies and exists.
    """
    try:
        kvk_info = _KVK_SERVICE.retrieve(kvk_nummer)  # we rely on caching to prevent retrieving
    except ValueError:
        return False

    return kvk_info is not None


def transform(kvk_info: Dict[str, Any], validations: Dict[str, bool]) -> Dict[str, Any]:
    """
    Retrieves the KvK (Chamber of Commerce) data of the given KvK Number (organization number)
    and adds these to the raw data
    """
    if not validations.get('kvk', False):
        return _EMPTY_DICT

    kvk_nummer = "unknown"
    kvk_info_extra = None

    try:
        kvk_nummer = kvk_info['kvkNumber']
        kvk_info_extra = _KVK_SERVICE.retrieve(kvk_nummer)
    except Exception:  # pylint: disable=broad-except
        kvk_info['error'] = f"failed to retrieve KvK information for number {kvk_nummer}"
        logging.error(kvk_info['error'])
        return kvk_info

    if kvk_info_extra is None:
        kvk_info['error'] = f"no information retrieved for KvK number {kvk_nummer}"
        logging.error(kvk_info['error'])
        return kvk_info

    return kvk_info_extra


class KvKTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        config.read("harrie5.conf")

    def test_validate_too_short(self):
        self.assertFalse(validate("123"))

    def test_validate_non_numerics(self):
        self.assertFalse(validate("aap"))

    def test_validate_non_existing(self):
        self.assertIsNone(validate("99999999"))

    def test_updating(self):
        result = transform("12345678")  # pylint: disable=no-value-for-parameter
        self.assertEqual("12345678", result["kvkNumber"])

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
