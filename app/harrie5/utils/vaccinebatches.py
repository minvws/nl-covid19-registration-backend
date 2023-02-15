#!/bin/env python3
import app.harrie5.modules  # pylint: disable=unused-import # noqa: F401 Need to import modules because of circular dependencies

from app.harrie5.models.vaccinebatch import VaccinationBatch
from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession


def get_vaccination_batches():
    session = HarrieSession()
    batches_response = session.get(config['VaccineBatches']['api_get_vaccine_batches'])

    batches = [VaccinationBatch(**batch) for batch in batches_response]
    return batches
