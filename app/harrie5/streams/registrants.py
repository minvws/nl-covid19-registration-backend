import queue
import time
from app.harrie5.config import config
from app.harrie5.streams._util import monitor_threads
from app.harrie5.modules.errorprinter import ErrorPrinter
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.dbwriter import DatabaseUpdateWriter
from app.harrie5.modules.post import Post
from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.model_registrants import RegistrantRequest

def start(_stream_args: list = None):
    queue_limit = int(config['main']['queuelimit'])

    # Request path
    error_queue = queue.Queue()
    notify_error_queue = queue.Queue()
    received_queue = queue.Queue()
    processed_queue = queue.Queue(queue_limit)
    posted_queue = queue.Queue(queue_limit)

    threads = [
        # Request path
        SimpleGet            (RegistrantRequest, error_queue, received_queue), # Collect unsynced registrants from harrie 4
        DatabaseUpdateWriter (RegistrantRequest, error_queue, received_queue, processed_queue), # Put them into the database
        Post                 (RegistrantRequest, error_queue, processed_queue, posted_queue), # Notify harrie-4
        SetDone              (RegistrantRequest, posted_queue, None), # Remove from worklist as done
        ErrorPrinter         (error_queue, notify_error_queue), # Print error message if processing failed
        SetFailed            (RegistrantRequest, notify_error_queue, None), # Remove from worklist as failed
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    while True:
        monitor_threads(threads)
        time.sleep(0.5)
