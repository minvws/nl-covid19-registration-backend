import queue

from app.harrie5.config import config

from app.harrie5.streams.stream import RedoStream

from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.dbget import DBGetConfig, DBGetRedo
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.encrypt import Encrypt
from app.harrie5.modules.write import WriteUpdateVaccinations

from app.harrie5.modules.debug import Debug

from app.harrie5.models.vaccinationredo import VaccinationRedo


def start(_stream_args: list = None, dbconfig=None):
    if not dbconfig:
        dbconfig = DBGetConfig()

    # First set up the needed queues
    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue()  # Fill my memory please
    received_queue = queue.Queue()  # Don't block please
    smimedecrypted_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    enriched_queue = queue.Queue(queue_limit)
    validated_queue = queue.Queue(queue_limit)
    encrypted_queue = queue.Queue(queue_limit)
    notifyerror_queue = queue.Queue(queue_limit)
    debug_queue = queue.Queue(queue_limit)
    # Now set up threads
    threads = [
        ErrorHandler(error_queue, notifyerror_queue),
        DBGetRedo(VaccinationRedo, error_queue, received_queue, config=dbconfig),
        Debug(VaccinationRedo, received_queue, debug_queue),
        DecryptSMIME(debug_queue, smimedecrypted_queue),
        DecryptEC(VaccinationRedo, smimedecrypted_queue, ecdecrypted_queue),
        Validate(VaccinationRedo, ecdecrypted_queue, validated_queue),
        Enrich(VaccinationRedo, validated_queue, enriched_queue),
        Encrypt(VaccinationRedo, enriched_queue, encrypted_queue),
        WriteUpdateVaccinations(VaccinationRedo, encrypted_queue, out_queue_timeout=5),
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = RedoStream(threads)
    stream.run()
    return stream
