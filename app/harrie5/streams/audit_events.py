import queue
from app.harrie5.config import config
from app.harrie5.models.auditevent import AuditEvent
from app.harrie5.streams.stream import Stream
from app.harrie5.modules.dbreader import RedisReader
from app.harrie5.modules.dbwriter import DatabaseWriter, RedisDelete
from app.harrie5.modules.error import ErrorHandler


def create_threads():
    queue_limit = int(config['main']['queuelimit'])

    # All jobs with errors
    error_queue = queue.Queue()

    # All audit events from redis
    audit_events_redis = queue.Queue()

    # All audit events that been written to backend_db
    written_audit_events = queue.Queue(queue_limit)

    return [
        # Get events from Redis DB
        RedisReader     (AuditEvent, error_queue, audit_events_redis),

        # Write audit trails to backend DB
        DatabaseWriter (AuditEvent, error_queue, audit_events_redis, written_audit_events),

        # Remove events from Redis DB
        RedisDelete     (AuditEvent, error_queue, written_audit_events),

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
