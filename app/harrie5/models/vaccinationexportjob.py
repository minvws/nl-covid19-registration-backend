import queue
from .vaccination import VaccinationRow
from .databasecollection import DatabaseCollection

class VaccinationExportJob(DatabaseCollection):
    row_class = VaccinationRow
    _config_section = "scheduler"

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        super().__init__(uuid, error_queue, query_args=[],**kwargs)
