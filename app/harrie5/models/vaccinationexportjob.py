from logging import error
import queue
from .model import Model
from .vaccination import VaccinationRow
from .databasecollection import DatabaseCollection
from app.harrie5.config import config

class VaccinationExportJob(DatabaseCollection):
    row_class = VaccinationRow
    name = "vaccination_export_job"

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        super().__init__(uuid, error_queue, query_args=[],**kwargs)