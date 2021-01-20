import queue
import time

from app.harrie5.config import config

from app.harrie5.streams._util import monitor_threads

from app.harrie5.modules.error import Error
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

from app.harrie5.model import Vaccination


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
        Get(Vaccination, errorQueue, receivedQueue),
        DecryptSMIME(receivedQueue, SMIMEdecryptedQueue),
        DecryptEC(Vaccination, SMIMEdecryptedQueue, ECdecryptedQueue),
        Validate(Vaccination, ECdecryptedQueue, validatedQueue),
        Enrich(Vaccination, validatedQueue, enrichedQueue),
        Encrypt(Vaccination, enrichedQueue, encryptedQueue),
        WriteVaccinations(Vaccination, encryptedQueue, writtenQueue),
        WriteMetrics(Vaccination, writtenQueue, metricsQueue),
        Notify(Vaccination, inQueues=(metricsQueue, notifyErrorQueue)),
        HeartBeat()
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}
    while True:
        monitor_threads(threads)
        time.sleep(0.5)
