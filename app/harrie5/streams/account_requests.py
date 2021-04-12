import queue
import time

from app.harrie5.modules.get import Get
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.encrypt import Encrypt
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.write import WriteAccountRequests
from app.harrie5.modules.notify import Notify

from app.harrie5.models.accountrequest import AccountRequest
from app.harrie5.config import config

from app.harrie5.streams.stream import Stream


##############################################################################
# Account requests creates new users that are requested through Harrie-7
# It works like vaccinations more or less, it can not use the Message object
# as used in vaccinations but probably something that matches it closely.
# The flow is also nearly the same:
#
# - Retrieve requests from Harrie-4 through an API
# - Decrypt SMIME
# - Decrypt EC
# - Enrich data
#    -- Get BIG nnumber (new) from database
#    -- Get BSN
#    -- Get KVK information (new)
# - validate
# - Write to DB
##############################################################################


def start(_stream_args: list = None):
    # First setup the needed queues
    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue(queue_limit)
    received_queue = queue.Queue(queue_limit)
    smime_decrypted_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    enriched_queue = queue.Queue(queue_limit)
    validated_queue = queue.Queue(queue_limit)
    encrypted_queue = queue.Queue(queue_limit)
    written_queue = queue.Queue(queue_limit)
    notify_error_queue = queue.Queue(queue_limit)

    # Now setup threads
    threads = [
        ErrorHandler(error_queue, notify_error_queue),
        Get(AccountRequest, error_queue, received_queue),
        DecryptSMIME(received_queue, smime_decrypted_queue),
        DecryptEC(AccountRequest, smime_decrypted_queue, ecdecrypted_queue),
        Validate(AccountRequest, ecdecrypted_queue, validated_queue),
        Enrich(AccountRequest, validated_queue, enriched_queue),
        Encrypt(AccountRequest, enriched_queue, encrypted_queue),
        WriteAccountRequests(AccountRequest, encrypted_queue, written_queue),
        Notify(AccountRequest, in_queues=[written_queue, notify_error_queue]),
    ]

    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
