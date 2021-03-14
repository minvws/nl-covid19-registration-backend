import queue
import time

from app.harrie5.config import config

from app.harrie5.streams._util import monitor_threads

from app.harrie5.modules.error import Error
from app.harrie5.modules.dbget import DBGet
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.encrypt import Encrypt
from app.harrie5.modules.write import WriteUpdateVaccinations
from app.harrie5.modules.cleanqueue import CleanQueue

from app.harrie5.model import VaccinationRedo


def start(_stream_args: list = None):
    # First setup the needed queues
    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue()  # Fill my memory please
    received_queue = queue.Queue()  # Don't block please
    smimedecrypted_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    enriched_queue = queue.Queue(queue_limit)
    validated_queue = queue.Queue(queue_limit)
    encrypted_queue = queue.Queue(queue_limit)
    written_queue = queue.Queue(queue_limit)
    notifyerror_queue = queue.Queue(queue_limit)

    # Now setup threads
    threads = [
        Error(error_queue, notifyerror_queue),
        DBGet(VaccinationRedo, error_queue, received_queue),
        DecryptSMIME(received_queue, smimedecrypted_queue),
        DecryptEC(VaccinationRedo, smimedecrypted_queue, ecdecrypted_queue),
        Validate(VaccinationRedo, ecdecrypted_queue, validated_queue),
        Enrich(VaccinationRedo, validated_queue, enriched_queue),
        Encrypt(VaccinationRedo, enriched_queue, encrypted_queue),
        WriteUpdateVaccinations(VaccinationRedo, encrypted_queue, written_queue),
        CleanQueue(VaccinationRedo, in_queues=(written_queue, )),
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    while True:
        monitor_threads(threads)
        time.sleep(0.5)
