import logging
from typing import Dict, Union
from dataclasses import dataclass, asdict

from app.harrie5.services.bsn import BSNOpvragenService

from app.harrie5.utils import format as hformat
from app.harrie5.config import config

_BSN_SERVICE = BSNOpvragenService()

def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['bsn', 'validations', 'type', 'year_of_birth']


# pylint: disable=too-many-instance-attributes
# returning 9 items is required
@dataclass(frozen=True)
class ReturnRecord:
    gender: str
    year_of_birth: Union[int, None]
    date_of_birth: Union[str, None]
    postal_code_digits: Union[int, None]
    city: str
    region: str
    firstname: str
    infix: str
    surname: str


_EMPTY_RECORD = ReturnRecord('o', None, None, None, '', '', '', '', '')
_EMPTY_DICT = asdict(_EMPTY_RECORD)


def transform(bsn: str, validations: Dict[str, bool], type_of_identification, year_of_birth) -> Dict[str, str]:
    if type_of_identification not in ["bsn", "dossier_vaccination"]:
        return _EMPTY_DICT  # Returns no keys so that none of the existing fields will be overwritten

    if type_of_identification not in ["bsn", "dossier_vaccination"] and not validations.get('bsn', False):
        return _EMPTY_DICT

    if bsn is None or bsn == '':
        if type_of_identification == 'bsn':
            raise TypeError()
        return _EMPTY_DICT

    bsn = hformat.bsn(bsn)

    try:
        result = _BSN_SERVICE.request(bsn)
    except ValueError as error:
        logging.info('failed to retrieve personal data; errors %s', error)
        return _EMPTY_DICT
    # we do not want to expose any details for people that have an indication
    # of secrecy

    if (
            config['bsn']['indicatie_geheim_gebruiken']
            and 'IndicatieGeheim' in result
            and result['IndicatieGeheim'].Werkelijk != 'Geen beperking'
        ):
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
        year_of_birth_int = year_of_birth

    try:
        bdate = result['Geboortedatum'].Werkelijk
        day = f"{bdate[-2:]}"
        month = f"{bdate[4:6]}"
        year = f"{bdate[:4]}"
        date_of_birth_formatted = f"{year}-{month}-{day}"
    except Exception:  # pylint: disable=broad-except
        logging.warning('could not parse birthdate')
        date_of_birth_formatted = ""

    try:
        # fmt: off
        postal_code_int = int(result['Postcode'].Werkelijk[:4]) \
                if result['Postcode'] is not None and result['Postcode'].Werkelijk is not None else None
        # fmt: on
    except Exception:  # pylint: disable=broad-except
        logging.warning('could not parse postal code')
        postal_code_int = None

    first_names = result['Voornamen'].Werkelijk
    last_name = result['Geslachtsnaam'].Werkelijk

    if not first_names and not last_name:
        logging.warning('This person does not have a first or last name')
        raise ValueError("First and last names are both empty")

    return asdict(
        ReturnRecord(
            result['Geslachtsaanduiding'].Werkelijk.lower(),
            year_of_birth_int,
            date_of_birth_formatted,
            postal_code_int,
            result['Woonplaatsnaam'].Werkelijk,
            result['GemeenteVanInschrijving'].Werkelijk,
            first_names,
            result['VoorvoegselGeslachtsnaam'].Werkelijk,
            last_name,
        )
    )
