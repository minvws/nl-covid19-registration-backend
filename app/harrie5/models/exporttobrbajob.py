import queue
from .vaccination import VaccinationNotExportedRow
from .databasecollection import DatabaseCollection


class ExportToBrbaJob(DatabaseCollection):
    row_class = VaccinationNotExportedRow
    name = "export_to_brba_job"

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        super().__init__(uuid, error_queue, query_args=[], **kwargs)
