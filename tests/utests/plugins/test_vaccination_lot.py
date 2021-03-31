from unittest import TestCase
from unittest.mock import Mock, patch

from datetime import datetime, timedelta
import psycopg2

import pytest

from app.harrie5.config import config

from app.harrie5.utils import vaccinebatches

from ..resources.mock_row_data import mock_vaccinebatches_row_data

table_columns = ["id", "hpk_code", "product_name", "lot_number", "entry_date", "expiration_date",
                 "created_at", "updated_at"]

@pytest.fixture(scope='module')
def mock_initialize():
    charge_numbers = []
    for row_data in mock_vaccinebatches_row_data:
        row = dict(zip(table_columns, row_data))
        charge_numbers.append(row)

    by_lot_number = {row['lot_number']: row for row in charge_numbers}
    first_delivery = {
        row['lot_number']: row['entry_date']
        for row in charge_numbers
    }

    return {
        'charge_numbers': charge_numbers,
        'by_lot_number': by_lot_number,
        'first_delivery': first_delivery
    }

@pytest.fixture
def mock_charge_numbers(mock_initialize):
    return mock_initialize['charge_numbers']

@pytest.fixture
def mock_by_lot_number(mock_initialize):
    return mock_initialize['by_lot_number']

@pytest.fixture
def mock_first_delivery(mock_initialize):
    return mock_initialize['first_delivery']

@pytest.fixture
def patch_mock_service(mock_charge_numbers, mock_by_lot_number, mock_first_delivery, monkeypatch):
    monkeypatch.setattr('app.harrie5.utils.vaccinebatches.ChargeNumberService.initialize', Mock())
    monkeypatch.setattr(psycopg2, 'connect', Mock())
    mock_service = vaccinebatches.ChargeNumberService()
    
    monkeypatch.setattr(mock_service, 'charge_numbers', mock_charge_numbers)
    monkeypatch.setattr(mock_service, 'by_lot_number', mock_by_lot_number)
    monkeypatch.setattr(mock_service, 'first_delivery', mock_first_delivery)
    monkeypatch.setattr('app.harrie5.plugins.vaccination_lot._service', mock_service)

@pytest.mark.usefixtures('patch_mock_service')
class TestVaccinationLot:

    def test_validate_no_args(self):
        """validate without arguments raises TypeError"""
        from app.harrie5.plugins.vaccination_lot import validate
        with pytest.raises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_validate_lotnumbers_correct_date(self):
        from app.harrie5.plugins.vaccination_lot import validate
        """validate with correct lot number"""
        assert validate('2021-01-18', 'EJ6795')
        assert validate('2021-01-18', '6795')
        assert validate('2021-01-18', 'Pfizer-BioNTech EJ6795')
        assert validate('2021-01-18', 'moderna 300042698')
        assert validate('2021-01-18', 'EMO0477') # EM0477
        assert validate('2021-01-18', 'EMO477') # EM0477

        # Assert ValueError:
        with pytest.raises(ValueError):
            validate('2021-01-18', 'EMOU77')  # EM0477

    def test_validate_lotnumbers_before_vaccination_date(self):
        from app.harrie5.plugins.vaccination_lot import validate
        with pytest.raises(Exception):
            validate('2020-01-18', 'EJ6795')

    def test_validate_lotnumbers_tomorrow_date(self):
        from app.harrie5.plugins.vaccination_lot import validate
        with pytest.raises(Exception):
            validate((datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'), 'EJ6795')

    def test_validate_lotnumbers_after_delivery(self):
        from app.harrie5.plugins.vaccination_lot import validate
        with pytest.raises(Exception):
            validate('2021-01-08', 'EJ6788')

    # To-do: run validate with different dates for the mock lot number

    def test_transform_no_args(self):
        """transform without arguments raises TypeError"""
        from app.harrie5.plugins.vaccination_lot import transform
        with pytest.raises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    def test_transform_find_hpk_code(self):
        """transform with valid lot_number to get hpk_code"""
        from app.harrie5.plugins.vaccination_lot import transform
        result = transform("EJ6795")
        assert result["lot_number"] == "EJ6795"
        assert result["hpk_code"] == 2924528

    def test_transform_repair_lot_number(self):
        """transform with broken lot_number, transform will return best match"""
        from app.harrie5.plugins.vaccination_lot import transform
        assert transform("6795")["lot_number"] == "EJ6795"
        assert transform("42721")["lot_number"] == "300042721"
        assert transform("ABV53")["lot_number"] == "ABV5300"
        assert transform("EM047")["lot_number"] == "EM0477"
        assert transform("EMO477")["lot_number"] == "EM0477"
        assert transform("EMO0477")["lot_number"] == "EM0477"

    def test_transform_invalid_lot_number(self):
        """transform with broken lot_number, transform will return best match"""
        from app.harrie5.plugins.vaccination_lot import transform
        with pytest.raises(ValueError):
            transform("INVALID")
