import queue
from .vaccination import VaccinationRow
from .databasecollection import DatabaseCollection


class ExportToRedisJob(DatabaseCollection):
    row_class = VaccinationRow
    name = "export_to_redis_job"

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        super().__init__(uuid, error_queue, query_args=[], **kwargs)
