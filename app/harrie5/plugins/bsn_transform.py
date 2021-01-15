from unittest import TestCase
import configparser
import logging
from typing import Dict, Union
from dataclasses import dataclass, asdict

from app.harrie5.modules.bsn.services import BSNOpvragenService
from ._utils import format_bsn

_CONFIG = configparser.ConfigParser()
with open('bsn-config.conf', 'r') as config_file:
    _CONFIG.read_file(config_file)

_BSN_SERVICE = BSNOpvragenService(_CONFIG)


def transformArgs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['bsn', 'validations']


@dataclass(frozen=True)
class ReturnRecord:
    gender: str
    year_of_birth: Union[int, None]
    date_of_birth_bsn: Union[str, None]
    postal_code_digits: Union[int, None]
    city: str
    region: str


_EMPTY_RECORD = ReturnRecord('o', None, None, None, '', '')
_EMPTY_DICT = asdict(_EMPTY_RECORD)


def transform(bsn: str, validations: Dict[str, bool]) -> Dict[str, str]:
    if not validations.get('bsn', False):
        return _EMPTY_DICT

    if bsn is None or bsn == '':
        raise TypeError()

    bsn = format_bsn(bsn)

    try:
        result = _BSN_SERVICE.request(bsn)
    except ValueError as e:
        logging.info(f'failed to retrieve personal data; errors {e}')
        return _EMPTY_DICT

    # we do not want to expose any details for people that have an indication
    # of secrecy
    if ('IndicatieGeheim' in result and
            result['IndicatieGeheim'].Werkelijk != 'Geen beperking'):

        return _EMPTY_DICT

    # NB: The BSN Service is our authoritative source.
    # We only return what we have received from there, and not the values we
    # received via manual entry. This as agreed and verified

    try:
        year_of_birth_int = int(result['Geboortedatum'].Werkelijk[:4]) \
                if result['Geboortedatum'] is not None and result['Geboortedatum'].Werkelijk is not None else None
    except Exception:
        logging.warning('could not parse date of birth')
        year_of_birth_int = None

    try:
        postal_code_int = int(result['Postcode'].Werkelijk[:4]) \
                if result['Postcode'] is not None and result['Postcode'].Werkelijk is not None else None
    except Exception:
        logging.warning('could not parse postal code')
        postal_code_int = None

    return asdict(ReturnRecord(
        result['Geslachtsaanduiding'].Werkelijk.lower(),
        year_of_birth_int,
        result['Geboortedatum'].Werkelijk,
        postal_code_int,
        result['Woonplaatsnaam'].Werkelijk,
        result['GemeenteVanInschrijving'].Werkelijk,
    ))


class Bsn_transformTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        with self.assertRaises(TypeError):
            transform()

    def test_bsn_fail(self):
        self.assertDictEqual(
            asdict(_EMPTY_RECORD), transform('123', {'bsn': True}))

    def test_good(self):
        t = transform('123456782', {'bsn': True})
        self.assertDictEqual(
            asdict(ReturnRecord(
                'm',
                2000,
                1234,
                'Test_Woonplaatsnaam',
                'Test_Gemeente van inschrijving'
            )),
            t
        )

    def runTest(self):
        """Required, makes that every test is run"""
        pass
