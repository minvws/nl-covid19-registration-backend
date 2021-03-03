from unittest import TestCase
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from app.harrie5.utils import vaccinebatches
from app.harrie5.config import config

_FIRST_EVER = datetime.strptime(config['main']['first_vaccination_date'], "%Y-%m-%d").date()
_service = vaccinebatches.ChargeNumberService()


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['date_of_vaccination', 'lot_number']


def validate(date_enc, lot_number: str):
    # This tries to correct lot numbers and throws an exception on an invalid lot number
    lot_number = _service.to_valid_lot_number(lot_number)
    # Convert the date of vaccination in the encrypted dataset to a date object
    date_enc = datetime.strptime(date_enc, "%Y-%m-%d").date()

    if _FIRST_EVER > date_enc:
        raise Exception("Vaccination date is before the date on which vaccinations started")
    if not date_enc < (datetime.now() + timedelta(days=1)).date():
        raise Exception("Vaccination date is after tomorrow")
    if not _service.get_entry_date(lot_number) <= date_enc:
        raise Exception("Vaccination date is before lot delivery date")
    #if not _service.get_expiration_date(lot_number) > date_enc:
    #    raise Exception("Vaccination date is after lot expiration date")
    return True

def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['lot_number']

@dataclass(frozen=True)
class ReturnRecord:
    batchnummer: str
    vaccinnaam: str

_EMPTY_RECORD = ReturnRecord(None, None)
_EMPTY_DICT = asdict(_EMPTY_RECORD)

def transform(lot_number: str):
    batchnummer = _service.to_valid_lot_number(lot_number)
    vaccinnaam = _service.get_hpk_code(batchnummer)
    return asdict(
        ReturnRecord(
            batchnummer,
            vaccinnaam
        )
    )

class VaccinationLotTest(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        with open('harrie5.conf', 'r') as conf:
            config.read_file(conf)

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with self.assertRaises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_validate_lotnumbers_correct_date(self):
        """validate with correct lot number"""
        self.assertTrue(validate('2021-01-18', 'EJ6795'))
        self.assertTrue(validate('2021-01-18', '6795'))
        self.assertTrue(validate('2021-01-18', 'Pfizer-BioNTech EJ6795'))
        self.assertTrue(validate('2021-01-18', 'moderna 300042698'))
        self.assertTrue(validate('2021-01-18', 'EMO0477'))  # EM0477
        self.assertTrue(validate('2021-01-18', 'EMO477'))  # EM0477

        # Assert ValueError:
        with self.assertRaises(ValueError):
            validate('2021-01-18', 'EMOU77')  # EM0477

    def test_validate_lotnumbers_before_vaccination_date(self):
        with self.assertRaises(Exception):
            validate('2020-01-18', 'EJ6795')

    def test_validate_lotnumbers_tomorrow_date(self):
        with self.assertRaises(Exception):
            validate((datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'), 'EJ6795')

    def test_validate_lotnumbers_after_delivery(self):
        with self.assertRaises(Exception):
            validate('2021-01-08', 'EJ6788')

    # To-do: inject mock data into the _plugin object and run validate with different dates for the mock lot number
