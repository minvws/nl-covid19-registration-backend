import queue

from app.harrie5.config import config
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.post import Post
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.collector import Collector
from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.models.auditrequest import AuditRequest
from app.harrie5.models.auditrow import AuditRow

def start(_stream_args: list = None): #pylint: disable=too-many-locals
    queue_limit = int(config['main']['queuelimit'])

    # Request path
    error_queue = queue.Queue(queue_limit)
    notify_error_queue = queue.Queue(queue_limit)
    received_queue = queue.Queue(queue_limit)
    smime_decrypted_queue = queue.Queue(queue_limit)
    ec_decrypted_queue = queue.Queue(queue_limit)
    checked_queue = queue.Queue(queue_limit)
    response_queue = queue.Queue(queue_limit)
    result_queue = queue.Queue(queue_limit)
    post_queue = queue.Queue(queue_limit)
    processed_error_queue = queue.Queue(queue_limit)
    fallback_error_queue = queue.Queue(queue_limit)

    # Row path
    row_error_queue = queue.Queue()
    row_input_queue = queue.Queue(queue_limit)

    threads = [
        # Request path
        SimpleGet           (AuditRequest, error_queue, received_queue),
        DecryptSMIME        (received_queue, smime_decrypted_queue),
        DecryptEC           (AuditRequest, smime_decrypted_queue, ec_decrypted_queue),
        CheckPermission     (AuditRequest, error_queue, ec_decrypted_queue, checked_queue),
        DatabaseReaderInput (AuditRequest, error_queue, checked_queue, row_input_queue,
            response_queue, row_error_queue),
        Collector           (AuditRequest, error_queue, response_queue, result_queue),
        DatabaseWriter      (AuditRequest, error_queue, result_queue, post_queue),
        Post                (AuditRequest, error_queue, post_queue),

        # Error Path
        ErrorHandler        (error_queue, processed_error_queue),
        DatabaseWriter      (AuditRequest, fallback_error_queue, processed_error_queue,
            notify_error_queue),
        ErrorHandler        (fallback_error_queue, notify_error_queue),
        Post                (AuditRequest, None, notify_error_queue),

        # Row path
        SetDone             (AuditRow, row_input_queue),
        SetFailed           (AuditRow, row_error_queue)
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
