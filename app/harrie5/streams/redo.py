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
from app.harrie5.modules.write import WriteMetrics
from app.harrie5.modules.notify import Notify
from app.harrie5.modules.heartbeat import HeartBeat

from app.harrie5.model import VaccinationRedo


def start():
    # First setup the needed queues
    queueLimit = int(config['main']['queuelimit'])
    errorQueue = queue.Queue(queueLimit)
    receivedQueue = queue.Queue(queueLimit)
    SMIMEdecryptedQueue = queue.Queue(queueLimit)
    ECdecryptedQueue = queue.Queue(queueLimit)
    enrichedQueue = queue.Queue(queueLimit)
    validatedQueue = queue.Queue(queueLimit)
    encryptedQueue = queue.Queue(queueLimit)
    writtenQueue = queue.Queue(queueLimit)
    metricsQueue = queue.Queue(queueLimit)
    notifyErrorQueue = queue.Queue(queueLimit)

    # Now setup threads
    threads = [
        Error(errorQueue, notifyErrorQueue),
        DBGet(VaccinationRedo, errorQueue, receivedQueue),
        DecryptSMIME(receivedQueue, SMIMEdecryptedQueue),
        DecryptEC(VaccinationRedo, SMIMEdecryptedQueue, ECdecryptedQueue),
        Validate(VaccinationRedo, ECdecryptedQueue, validatedQueue),
        Enrich(VaccinationRedo, validatedQueue, enrichedQueue),
        Encrypt(VaccinationRedo, enrichedQueue, encryptedQueue),
        WriteUpdateVaccinations(VaccinationRedo, encryptedQueue, writtenQueue),
        WriteMetrics(VaccinationRedo, writtenQueue, metricsQueue),
        Notify(VaccinationRedo, inQueues=(metricsQueue, notifyErrorQueue)),
        HeartBeat()
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}
    while True:
        monitor_threads(threads)
        time.sleep(0.5)
