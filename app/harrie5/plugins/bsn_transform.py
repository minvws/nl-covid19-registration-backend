import unittest
from unittest import TestCase
import logging
from typing import Dict, Union
from dataclasses import dataclass, asdict

from app.harrie5.services.bsn import BSNOpvragenService
from app.harrie5.utils import format as hformat

_BSN_SERVICE = BSNOpvragenService()


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['bsn', 'validations', 'date_of_birth_bsn', 'type']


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


def transform(bsn: str, validations: Dict[str, bool], date_of_birth_bsn: str, mytype: str) -> Dict[str, str]:
    if not validations.get('bsn', False) and date_of_birth_bsn:
        return _EMPTY_DICT

    if not mytype == "bsn":  # pylint: disable=redefined-builtin
        return _EMPTY_DICT

    if bsn is None or bsn == '':
        raise TypeError()

    bsn = hformat.bsn(bsn)

    try:
        result = _BSN_SERVICE.request(bsn)
    except ValueError as error:
        logging.info('failed to retrieve personal data; errors %s', error)
        return _EMPTY_DICT

    # we do not want to expose any details for people that have an indication
    # of secrecy
    if 'IndicatieGeheim' in result and result['IndicatieGeheim'].Werkelijk != 'Geen beperking':
        return _EMPTY_DICT

    # NB: The BSN Service is our authoritative source.
    # We only return what we have received from there, and not the values we
    # received via manual entry. This as agreed and verified

    try:
        # fmt: off
        year_of_birth_int = int(result['Geboortedatum'].Werkelijk[:4]) \
                if result['Geboortedatum'] is not None and result['Geboortedatum'].Werkelijk is not None else None
        # fmt: on
    except Exception:  # pylint: disable=broad-except
        logging.warning('could not parse date of birth')
        year_of_birth_int = None

    try:
        # fmt: off
        postal_code_int = int(result['Postcode'].Werkelijk[:4]) \
                if result['Postcode'] is not None and result['Postcode'].Werkelijk is not None else None
        # fmt: on
    except Exception:  # pylint: disable=broad-except
        logging.warning('could not parse postal code')
        postal_code_int = None
    return asdict(
        ReturnRecord(
            result['Geslachtsaanduiding'].Werkelijk.lower(),
            year_of_birth_int,
            result['Geboortedatum'].Werkelijk,
            postal_code_int,
            result['Woonplaatsnaam'].Werkelijk,
            result['GemeenteVanInschrijving'].Werkelijk,
        )
    )


class BsnTransformTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def test_no_args(self):
        with self.assertRaises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_bsn_fail(self):
        self.assertDictEqual(asdict(_EMPTY_RECORD), transform('123', {'bsn': True}))  # pylint: disable=no-value-for-parameter

    @unittest.skip("Could not find the TLS certificate file, invalid path: resources/cert/bsn-server-test-crt.key")
    def test_good(self):
        totest = transform('123456782', {'bsn': True}, '01-01-2000', 'bsn')
        self.assertDictEqual(
            asdict(
                ReturnRecord(
                    gender='m',
                    year_of_birth=2000,
                    postal_code_digits=1234,
                    city='Test_Woonplaatsnaam',
                    region='Test_Gemeente van inschrijving',
                )
            ),
            totest,
        )

    def runTest(self):  # pylint: disable=invalid-name
        """Required, makes that every test is run"""
