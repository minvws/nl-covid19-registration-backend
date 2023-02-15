import queue
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.config import config
from app.harrie5.modules.post import Post
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.collector import Collector
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.models.inspectionrow import InspectionRow
from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.models.inspectionrequest import InspectionRequest

from app.harrie5.modules.get import SimpleGet


def start(_stream_args: list = None):  # pylint: disable=too-many-locals
    queue_limit = int(config['main']['queuelimit'])

    error_queue = queue.Queue()
    received_queue = queue.Queue(queue_limit)
    smimedecrypted_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    notifyerror_queue = queue.Queue(queue_limit)
    permission_checked_queue = queue.Queue(queue_limit)
    processed_rows_queue = queue.Queue(queue_limit)
    result_queue = queue.Queue(queue_limit)
    audit_log_written_queue = queue.Queue(queue_limit)

    # Row path
    row_error_queue = queue.Queue()
    row_input_queue = queue.Queue(queue_limit)
    row_decrypted_queue = queue.Queue(queue_limit)

    threads = [
        SimpleGet(InspectionRequest, error_queue, received_queue),
        DecryptSMIME(received_queue, smimedecrypted_queue),
        DecryptEC(InspectionRequest, smimedecrypted_queue, ecdecrypted_queue),
        CheckPermission(InspectionRequest, error_queue, ecdecrypted_queue, permission_checked_queue),
        DatabaseReaderInput(
            InspectionRequest,
            error_queue,
            permission_checked_queue,
            row_input_queue,
            processed_rows_queue,
            row_error_queue,
        ),  # pylint: disable=line-too-long
        # Log audit trails for inspection requests:
        DatabaseWriter(InspectionRequest, error_queue, result_queue, audit_log_written_queue),
        # Post the results back to harrie 4:
        Post(InspectionRequest, error_queue, audit_log_written_queue),
        # Collect all rows resulting from a request (this waits for the processing of all individual rows to complete).
        Collector(InspectionRequest, error_queue, processed_rows_queue, result_queue),
        # Error path
        ErrorHandler(error_queue, notifyerror_queue),
        Post(InspectionRequest, None, notifyerror_queue),
        # Row path
        Decrypt(InspectionRow, row_error_queue, row_input_queue, row_decrypted_queue),  # Decrypt the encrypted fields
        SetDone(InspectionRow, row_decrypted_queue),  # Signal that processing of the row has been completed
        SetFailed(InspectionRow, row_error_queue),  # Signal that processing of the row has failed
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
