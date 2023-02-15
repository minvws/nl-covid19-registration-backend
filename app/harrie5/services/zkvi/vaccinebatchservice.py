import logging
import datetime

from app.harrie5.config import config
from app.harrie5.utils.vaccinebatches import get_vaccination_batches
from app.harrie5.models.vaccinebatch import VaccinationBatch


class VaccinationBatchService:
    def __init__(self):
        self._vaccination_batches = None
        self._expires_at = None

    def _get_vaccination_batches(self):
        if self._expires_at and self._expires_at <= datetime.datetime.now():
            self._vaccination_batches = None

        if not self._vaccination_batches:
            self._vaccination_batches = {batch.lot_number: batch for batch in get_vaccination_batches()}
            expires_in = int(config['VaccineBatches']['expires_in'])
            current_time = datetime.datetime.now()
            self._expires_at = current_time + datetime.timedelta(0, expires_in)

        return self._vaccination_batches

    vaccination_batches = property(
        fget=_get_vaccination_batches
    )

    def to_valid_lot_number(self, lot_number: str, case_insensitive: bool = False, attempts: int = 0) -> str:
        if not lot_number:
            raise ValueError('cannot convert empty batch number to valid batch number')

        if case_insensitive:
            lot_number = lot_number.upper()
        lot_number = lot_number.replace(" ", "")
        lot_number = lot_number.replace("EMO0", "EM0")
        lot_number = lot_number.replace("EMO", "EM0")

        valid_alternatives = []
        if lot_number in self.vaccination_batches:
            return lot_number

        for batch_number_user, retrieved_instance in self.vaccination_batches.items():
            # catch cases where people have entered '6795' --> EJ6795
            # 6795... moderna 300046795 --> 300046795
            if batch_number_user.find(lot_number) >= 0:
                valid_alternatives.append(retrieved_instance.lot_number)

            # 'Pfizer-BioNTech EJ6795'  --> EJ6795
            elif lot_number.find(batch_number_user) >= 0:
                valid_alternatives.append(retrieved_instance.lot_number)

        if not valid_alternatives and attempts >= 2:
            raise ValueError('could not recuperate batch number ("{}")'.format(lot_number))

        if not valid_alternatives:
            attempts += 1
            return self.to_valid_lot_number(lot_number, case_insensitive, attempts)

        if len(valid_alternatives) == 1:
            return valid_alternatives[0]

        logging.warning('found %d valid alternatives for batch number %s', len(valid_alternatives), lot_number)
        return sorted(valid_alternatives, key=len)[0]

    def get_batch(self, lot_number: str) -> VaccinationBatch:
        return self.vaccination_batches[lot_number]
