import queue
from app.harrie5.config import config
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.scheduler import Scheduler
from app.harrie5.modules.brbaexport import BrBaExport

from app.harrie5.models.exporttobrbajob import ExportToBrbaJob

def create_threads():
    queue_limit = int(config['main']['queuelimit'])

    # All jobs with errors
    error_queue = queue.Queue()

    # All create vaccination export jobs
    create_vaccination_export_jobs = queue.Queue()

    # All account jobs that contain vaccinations that needs to be exported to Brba
    vaccinations = queue.Queue(queue_limit)

    return [
        Scheduler(ExportToBrbaJob,  error_queue, create_vaccination_export_jobs),
        # Get PubKey
        DatabaseReaderInput(
            ExportToBrbaJob,
            error_queue,
            in_queue=create_vaccination_export_jobs,
            collection_queue=vaccinations),

        # Redis Export
        BrBaExport(ExportToBrbaJob, error_queue, in_queue=vaccinations),

        # Mark jobs as failed
        ErrorHandler(error_queue),
    ]

def start(_stream_args: list = None):
    threads = create_threads()

    for thread in threads:
        if not thread.is_alive():
            thread.start()

    threads = {thread.name: (thread, thread.__initargs__) for thread in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
