import queue
import time
from app.harrie5.config import config
from app.harrie5.streams._util import monitor_threads
from app.harrie5.modules.errorprinter import ErrorPrinter
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.post import Post
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.filter import Filter
from app.harrie5.modules.dbreader import DatabaseReader
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.collector import Collector
from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.model_inspections import InspectionRequest, InspectionRow

def start(_stream_args: list = None):
    queue_limit = int(config['main']['queuelimit'])

    # Request path
    error_queue = queue.Queue()
    notify_error_queue = queue.Queue()
    received_queue = queue.Queue()
    checked_queue = queue.Queue(queue_limit)
    response_queue = queue.Queue(queue_limit)
    result_queue = queue.Queue(queue_limit)
    written_queue = queue.Queue(queue_limit)

    # Row path
    row_error_queue = queue.Queue()
    row_input_queue = queue.Queue(queue_limit)
    row_decrypted_queue = queue.Queue(queue_limit)
    row_enriched_queue = queue.Queue(queue_limit)
    row_filtered_queue =  queue.Queue(queue_limit)
    row_processed_queue = queue.Queue(queue_limit)

    threads = [
        # Request path
        SimpleGet       (InspectionRequest, error_queue, received_queue), # Collect requests from harrie 4
        CheckPermission (InspectionRequest, error_queue, received_queue, checked_queue), # Check permissions
        DatabaseReader  (InspectionRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue), # read vaccination records from the database
        Collector       (InspectionRequest, error_queue, response_queue, result_queue), # Collect all rows resulting from a request (this waits for the processing of all individual rows to complete)
        DatabaseWriter  (InspectionRequest, error_queue, result_queue, written_queue),
        Post            (InspectionRequest, error_queue, written_queue), # Post the result back to harrie 4
        ErrorPrinter    (error_queue, notify_error_queue),
        Post            (InspectionRequest, None, notify_error_queue), # Post the failed requests back to harrie 4

        # Row path
        Decrypt         (InspectionRow, row_error_queue, row_input_queue, row_decrypted_queue), # Decrypt the encrypted fields
        Enrich          (InspectionRow, row_decrypted_queue, row_enriched_queue), # Modify the records read from the database
        Filter          (InspectionRow, row_enriched_queue, row_filtered_queue), # Check if the row passes the requests filter
        SetDone         (InspectionRow, row_filtered_queue, row_processed_queue), # Signal that processing of the row has been completed
        SetFailed       (InspectionRow, row_error_queue), # Signal that processing of the row has failed
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    while True:
        monitor_threads(threads)
        time.sleep(0.5)
