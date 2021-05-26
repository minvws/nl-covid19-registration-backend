import queue
from app.harrie5.config import config
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.scheduler import Scheduler
from app.harrie5.modules.redisexport import RedisExport

from app.harrie5.models.vaccinationexportjob import VaccinationExportJob

def create_threads():
    queue_limit = int(config['main']['queuelimit'])

    # All jobs with errors
    error_queue = queue.Queue()

    # All create admin jobs
    create_vaccination_export_jobs = queue.Queue()

    # All account jobs that contain information from the frontend (harrie-4)
    vaccinations = queue.Queue(queue_limit)

    return [
        Scheduler(VaccinationExportJob,  error_queue, create_vaccination_export_jobs),
        # Get PubKey
        DatabaseReaderInput(
            VaccinationExportJob,
            error_queue,
            in_queue=create_vaccination_export_jobs,
            collection_queue=vaccinations),

        # Redis Export
        RedisExport(VaccinationExportJob, error_queue, in_queue=vaccinations),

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
