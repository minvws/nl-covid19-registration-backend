import unittest
from unittest import TestCase
import re
from unidecode import unidecode
from app.harrie5.utils import format as hformat

from app.harrie5.services.bsn import BSNOpvragenService
import app.harrie5.modules.fuzzy as fuzzy

regex_digits = re.compile(r'\d+$')


_BSN_SERVICE = BSNOpvragenService()


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn', 'surname', 'date_of_birth', 'type']


def validate(bsn: str, surname: str, year_of_birth: str, type: str) -> bool:  # pylint: disable=redefined-builtin
    """
    Validate if a person with the given attributes exists.

    bsn: str
        the BSN of the individual
    achternaam: str
        the surname of the individual
    geboortejaar: str
        the year of birth of the individual.
        This can be of the form YYYY-MM-DD or just YYYY. We only need the YYYY part, so we trim this field to length 4

    Some 'fuzzy' matching is done, following the following rules:
    - retrieval of person details with the given bsn can be done through the API
    - AND the registered year of birth is identical to the given year of birth
    - AND either:
      - the registered surname is identical to the given surname
      - OR the (lower case version of) the surname is identical to the (lower case version) of the given surname
      - OR the (lower case version of) the surname has a similarity of more than 0.85 to the (lower case) given surname
      - OR we have a registered prefix of the surname (van, van der, etc) AND
        - the (lower case) prefix + surname has a similarity of more than 0.85 to the (lower case) given surname OR
        - OR the (lower case) surname + postfix has a similarity of more than 0.85 to the (lower case) given surname

    Here, similarity is calculated using the Jaro-Winkler similarity (ranging from 0.0 [totally different] to 1.0
    [identical]). See https://en.wikipedia.org/wiki/Jaro%E2%80%93Winkler_distance

    So, we match:
      - 'Hendrix' == 'Hendrix' -- identical
      - 'hendrix' == 'hendrix' -- identical in lower case versions
      - 'hendricks' ~ 'hendrix' similarity 0.9047619047619048
      - 'hendrix' ~ 'van hendrix' (similarity 0.8311688311688311)
    """
    if not type == "bsn":
        return False # Registration type is not BSN, do not validate

    if not bsn or not year_of_birth or not surname:
        raise Exception('BSN: Received insufficient data to validate against.')

    year_of_birth = hformat.year_of_birth(year_of_birth)
    bsn = hformat.bsn(bsn)

    try:
        bsnresult = _BSN_SERVICE.request(bsn)
    except ValueError as error:
        raise Exception('BSN: Failed to retrieve persoon data from BSN.') from error

    if bsnresult['Geboortedatum'].Werkelijk[:4] != year_of_birth:
        raise Exception('BSN: Failed because year of birth not identical.')

    matched, _ = fuzzy.match_with_suffix(bsnresult['Geslachtsnaam'].Werkelijk, surname,
                                         bsnresult['VoorvoegselGeslachtsnaam'].Werkelijk)
    if matched:
        return matched
    pattern = re.compile(r'\w+')
    for namepart in re.findall(pattern, surname) + re.findall(pattern, unidecode(surname)):
        matched, _ = fuzzy.match_with_suffix(bsnresult['Geslachtsnaam'].Werkelijk, namepart,
                                             bsnresult['VoorvoegselGeslachtsnaam'].Werkelijk)
        if matched:
            return matched
    for namepart in re.findall(pattern, bsnresult['Geslachtsnaam'].Werkelijk) +\
                    re.findall(pattern, unidecode(bsnresult['Geslachtsnaam'].Werkelijk)):
        matched, _ = fuzzy.match_with_suffix(namepart, surname, bsnresult['VoorvoegselGeslachtsnaam'].Werkelijk)
        if matched:
            return matched

    raise Exception('BSN: Failed because name is not identical or fuzzy matching.')


class BsnTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_bsn_fail(self):
        with self.assertRaises(Exception):
            validate('123', 'Test_Geslachtsnaam', '2000')  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_someone_else(self):
        with self.assertRaises(Exception):
            validate('123456782', 'Deze Niet', '2000')  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_different_year(self):
        with self.assertRaises(Exception):
            validate('123456782', 'Test_Geslachtsnaam', '1980')  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_close_by_name(self):
        self.assertTrue(validate('123456782', 'Test_Geslachtsnamen', '2000', 'bsn'))

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_good(self):
        self.assertTrue(validate('123456782', 'Test_Geslachtsnaam', '2000', 'bsn'))

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
