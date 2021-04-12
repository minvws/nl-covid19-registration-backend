import queue
import time

from app.harrie5.config import config

from app.harrie5.streams.stream import Stream

from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.get import Get
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.encrypt import Encrypt
from app.harrie5.modules.write import WriteVaccinations
from app.harrie5.modules.write import WriteMetrics
from app.harrie5.modules.notify import Notify
from app.harrie5.modules.heartbeat import HeartBeat

from app.harrie5.models.vaccination import Vaccination


def start(_stream_args: list = None):
    # First setup the needed queues
    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue(queue_limit)
    received_queue = queue.Queue(queue_limit)
    smimedecrypted_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    enriched_queue = queue.Queue(queue_limit)
    validated_queue = queue.Queue(queue_limit)
    encrypted_queue = queue.Queue(queue_limit)
    written_queue = queue.Queue(queue_limit)
    metrics_queue = queue.Queue(queue_limit)
    notifyerror_queue = queue.Queue(queue_limit)

    # Now setup threads
    threads = [
        ErrorHandler(error_queue, notifyerror_queue),
        Get(Vaccination, error_queue, received_queue),
        DecryptSMIME(received_queue, smimedecrypted_queue),
        DecryptEC(Vaccination, smimedecrypted_queue, ecdecrypted_queue),
        Validate(Vaccination, ecdecrypted_queue, validated_queue),
        Enrich(Vaccination, validated_queue, enriched_queue),
        Encrypt(Vaccination, enriched_queue, encrypted_queue),
        WriteVaccinations(Vaccination, encrypted_queue, written_queue),
        WriteMetrics(Vaccination, written_queue, metrics_queue),
        Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue]),
        HeartBeat()
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
