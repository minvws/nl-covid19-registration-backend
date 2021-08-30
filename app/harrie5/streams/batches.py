import queue
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.models.vaccinebatchsync import VaccineBatchSync
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.post import Post
from app.harrie5.modules.dbreader import DatabaseReader

from app.harrie5.config import config
from app.harrie5.streams.stream import Stream


def start(_stream_args: list = None): #pylint: disable=too-many-locals
    queue_limit = int(config['main']['queuelimit'])

    error_queue = queue.Queue()
    unsynched_batches = queue.Queue()
    synced_batches = queue.Queue(queue_limit)

    threads = [
        DatabaseReader(VaccineBatchSync, error_queue, unsynched_batches),
        Post(VaccineBatchSync, error_queue, unsynched_batches, synced_batches),
        DatabaseWriter(VaccineBatchSync, error_queue, synced_batches),
        ErrorHandler(error_queue)
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
