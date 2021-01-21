import queue
import time

from ._util import monitor_threads

from app.harrie5.modules.get import Get
from app.harrie5.modules.error import Error
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.encrypt import Encrypt
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.write import WriteAccountRequests
from app.harrie5.modules.notify import Notify

from app.harrie5.model import AccountRequest
from app.harrie5.config import config


"""
Account requests creates new users that are requested through Harrie-7
It works like vaccinations more or less, it can not use the Message object
as used in vaccinations but probably something that matches it closely.
The flow is also nearly the same:

- Retrieve requests from Harrie-4 through an API
- Decrypt SMIME
- Decrypt EC
- Enrich data
    -- Get BIG nnumber (new) from database
    -- Get BSN
    -- Get KVK information (new)
- validate
- Write to DB
"""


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
    notifyErrorQueue = queue.Queue(queueLimit)

    # Now setup threads
    threads = [
        Error(errorQueue, notifyErrorQueue),
        Get(AccountRequest, errorQueue, receivedQueue),
        DecryptSMIME(receivedQueue, SMIMEdecryptedQueue),
        DecryptEC(AccountRequest, SMIMEdecryptedQueue, ECdecryptedQueue),
        Validate(AccountRequest, ECdecryptedQueue, validatedQueue),
        Enrich(AccountRequest, validatedQueue, enrichedQueue),
        Encrypt(AccountRequest, enrichedQueue, encryptedQueue),
        WriteAccountRequests(AccountRequest, encryptedQueue, writtenQueue),
        Notify(AccountRequest, inQueues=(writtenQueue, notifyErrorQueue)),
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}
    while True:
        monitor_threads(threads)
        time.sleep(0.5)
