import queue

from app.harrie5.config import config
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.post import Post
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.filter import Filter
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.collector import Collector
from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.models.inspectionrequest import InspectionRequest
from app.harrie5.models.inspectionrow import InspectionRow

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

    threads = [
        # Request path
        SimpleGet       (InspectionRequest, error_queue, received_queue), # Collect requests from harrie 4
        CheckPermission (InspectionRequest, error_queue, received_queue, checked_queue), # Check permissions
        DatabaseReaderInput  (InspectionRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue), # read vaccination records from the database. pylint: disable=line-too-long
        Collector       (InspectionRequest, error_queue, response_queue, result_queue), # Collect all rows resulting from a request (this waits for the processing of all individual rows to complete). pylint: disable=line-too-long
        DatabaseWriter  (InspectionRequest, error_queue, result_queue, written_queue),
        Post            (InspectionRequest, error_queue, written_queue), # Post the result back to harrie 4
        ErrorHandler    (error_queue, notify_error_queue),
        Post            (InspectionRequest, None, notify_error_queue), # Post the failed requests back to harrie 4

        # Row path
        Decrypt         (InspectionRow, row_error_queue, row_input_queue, row_decrypted_queue), # Decrypt the encrypted fields
        Enrich          (InspectionRow, row_decrypted_queue, row_enriched_queue), # Modify the records read from the database
        Filter          (InspectionRow, row_enriched_queue, row_filtered_queue), # Check if the row passes the requests filter
        SetDone         (InspectionRow, row_filtered_queue), # Signal that processing of the row has been completed
        SetFailed       (InspectionRow, row_error_queue), # Signal that processing of the row has failed
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
