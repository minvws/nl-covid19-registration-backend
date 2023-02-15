from datetime import datetime, timedelta
from app.harrie5.services.zkvi.vaccinebatchservice import VaccinationBatchService
from app.harrie5.config import config

_FIRST_EVER = datetime.strptime(config['main']['first_vaccination_date'], "%Y-%m-%d").date()
_service = VaccinationBatchService()


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['date_of_vaccination', 'lot_number']


def validate(date_enc, lot_number):
    # This tries to correct lot numbers and throws an exception on an invalid lot number
    lot_number = _service.to_valid_lot_number(lot_number)
    # Convert the date of vaccination in the encrypted dataset to a date object
    date_enc = datetime.strptime(date_enc, "%Y-%m-%d").date()

    if _FIRST_EVER > date_enc:
        raise Exception("Vaccination date is before the date on which vaccinations started")
    if not date_enc < (datetime.now() + timedelta(days=1)).date():
        raise Exception("Vaccination date is after tomorrow")
    if not _service.get_batch(lot_number).entry_date <= date_enc:
        raise Exception("Vaccination date is before lot delivery date")

    return True


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['lot_number']


def transform(lot_number):
    lot_number = _service.to_valid_lot_number(lot_number)
    hpk_code = _service.get_batch(lot_number).hpk_code
    return {'lot_number': lot_number, 'hpk_code': hpk_code}
