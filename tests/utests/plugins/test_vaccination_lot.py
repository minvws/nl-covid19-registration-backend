from datetime import datetime, timedelta
import time
import pytest

from app.harrie5.config import config
from app.harrie5.models.vaccinebatch import VaccinationBatch


##
# This fixture is needed to import transform after the patch_mock_service
# has been applied. Ugly work-around to patch a global variable
# in a to-be imported file.
##
@pytest.fixture
def transform():
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.vaccination_lot import transform

    return transform


@pytest.fixture
def validate():
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.vaccination_lot import validate

    return validate


class TestVaccinationLot:

    # pylint: disable=redefined-outer-name
    def test_validate_no_args(self, validate):
        """validate without arguments raises TypeError"""
        with pytest.raises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name
    def test_validate_lotnumbers_correct_date(self, validate):
        """validate with correct lot number"""
        assert validate('2021-01-18', 'EJ6795')
        assert validate('2021-01-18', '6795')
        assert validate('2021-01-18', 'Pfizer-BioNTech EJ6795')
        assert validate('2021-01-18', 'moderna 300042698')
        assert validate('2021-01-18', 'EMO0477')  # EM0477
        assert validate('2021-01-18', 'EMO477')  # EM0477

        # Assert ValueError:
        with pytest.raises(ValueError):
            validate('2021-01-18', 'EMOU77')  # EM0477

    # pylint: disable=redefined-outer-name
    def test_validate_lotnumbers_before_vaccination_date(self, validate):
        with pytest.raises(Exception):
            validate('2020-01-18', 'EJ6795')

    # pylint: disable=redefined-outer-name
    def test_validate_lotnumbers_tomorrow_date(self, validate):
        with pytest.raises(Exception):
            validate((datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d'), 'EJ6795')

    # pylint: disable=redefined-outer-name
    def test_validate_lotnumbers_after_delivery(self, validate):
        with pytest.raises(Exception):
            validate('2021-01-08', 'EJ6788')

    # To-do: run validate with different dates for the mock lot number

    # pylint: disable=redefined-outer-name
    def test_transform_no_args(self, transform):
        """transform without arguments raises TypeError"""
        with pytest.raises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name
    def test_transform_find_hpk_code(self, transform):
        """transform with valid lot_number to get hpk_code"""
        result = transform("EJ6795")
        assert result["lot_number"] == "EJ6795"
        assert result["hpk_code"] == 2924528

    # pylint: disable=redefined-outer-name
    def test_transform_repair_lot_number(self, transform):
        """transform with broken lot_number, transform will return best match"""
        assert transform("6795")["lot_number"] == "EJ6795"
        assert transform("42721")["lot_number"] == "300042721"
        assert transform("ABV53")["lot_number"] == "ABV5300"
        assert transform("EM047")["lot_number"] == "EM0477"
        assert transform("EMO477")["lot_number"] == "EM0477"
        assert transform("EMO0477")["lot_number"] == "EM0477"

    # pylint: disable=redefined-outer-name
    def test_transform_invalid_lot_number(self, transform):
        """transform with broken lot_number, transform will return best match"""
        with pytest.raises(ValueError):
            transform("INVALID")


# pylint: disable=unused-argument, redefined-outer-name, import-outside-toplevel
def test_get_new_vaccination_batches(mocker, monkeypatch, transform):
    config['VaccineBatches']['expires_in'] = str(1)
    from app.harrie5.services.zkvi.vaccinebatchservice import VaccinationBatchService
    collection = VaccinationBatchService()

    assert collection.get_batch('EM0477')
    time.sleep(1)

    mocker.patch(
        "app.harrie5.services.zkvi.vaccinebatchservice.get_vaccination_batches",
        return_value=[VaccinationBatch(
            id=1,
            hpk_code=1234567,
            product_name="New batch",
            lot_number="AB0987",
            entry_date=datetime.strptime("2023-02-07", "%Y-%m-%d").date(),
            expiration_date="2024-01-01",
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )]
    )

    assert collection.get_batch('AB0987')
    with pytest.raises(KeyError):
        collection.get_batch('EM0477')
