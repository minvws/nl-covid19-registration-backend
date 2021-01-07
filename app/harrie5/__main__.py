#!/bin/env python


import logging
import time
import configparser
import argparse
import queue

from .modules.error import Error
from .modules.get import Get
from .modules.decryptsmime import DecryptSMIME
from .modules.decryptec import DecryptEC
from .modules.enrich import Enrich
from .modules.validate import Validate
from .modules.write import Write
from .modules.notify import Notify
from .modules.administrators import AdminRegistration


def main():
    parser = argparse.ArgumentParser(prog='Harrie5')
    parser.add_argument('-c', '--config',
                        help='Configuration file',
                        default='harrie5.conf',
                        type=argparse.FileType('r'))
    parser.add_argument('--message',
                        help='Process only message with uuid <value>')
    # TODO: BSN is not yet handled anywhere
    parser.add_argument('--bsn',
                        help=('message shoudl contain bsn <value>'
                              'only in combination with --message'))
    args = parser.parse_args()
    if args.bsn is not None and args.message is None:
        parser.error('--bsn requires --message.')
    config = configparser.ExtendedInterpolation()
    config.read_file(args.config)
    logging.basicConfig(
        level=getattr(logging, config['main']['loglevel']),
        format=config['main']['logformat'])
    logging.handlers.SysLogHandler(address=(config['main']['loglocation']))
    # Some modules tend to spew lots of (possibly private) data
    # We'll set the loglevel to CRITICAL for those.
    logging.getLogger("zeep").setLevel(logging.CRITICAL)
    logging.getLogger("urllib3").setLevel(logging.CRITICAL)
    logging.getLogger("requests").setLevel(logging.CRITICAL)

    # First setup the needed queues
    queueLimit = int(config['main']['queuelimit'])
    errorQueue = queue.Queue(queueLimit)
    receivedQueue = queue.Queue(queueLimit)
    SMIMEdecryptedQueue = queue.Queue(queueLimit)
    ECdecryptedQueue = queue.Queue(queueLimit)
    enrichedQueue = queue.Queue(queueLimit)
    validatedQueue = queue.Queue(queueLimit)
    writtenQueue = queue.Queue(queueLimit)
    notifyErrorQueue = queue.Queue(queueLimit)

    # Now setup threads
    threads = [
        Error(errorQueue, notifyErrorQueue, config=config),
        Get(errorQueue, receivedQueue, config=config, message=args.message),
        DecryptSMIME(receivedQueue, SMIMEdecryptedQueue, config=config),
        DecryptEC(SMIMEdecryptedQueue, ECdecryptedQueue, config=config),
        Validate(ECdecryptedQueue, validatedQueue, config=config),
        Enrich(validatedQueue, enrichedQueue, config=config),
        Write(enrichedQueue, writtenQueue, config=config),
        Notify(inQueues=(writtenQueue, notifyErrorQueue), config=config)
    ]
    if config['main'].getboolean('run_admin_reg_thread'):
        # Admin registration can also run standalone, only
        # start it when it is configured.
        threads.append(AdminRegistration(config))
    threads = {t.name: (t, t.__initargs__) for t in threads}
    while True:
        monitor_threads(threads)


def monitor_threads(threads):
    for (name, (thread, (args, kwargs))) in threads.items():
        try:
            alive = thread.check_timeout(timeout=0.0)
        except TimeoutError:
            alive = False
            logging.debug("Dead thread: {}".format(name))
        if not alive:
            newThread = type(thread)(*args, **kwargs)
            threads[name] = (newThread, newThread.__initargs__)
            logging.debug("Thread {} was restarted".format(name))
            return True
        else:
            time.sleep(1)
            return False


if __name__ == '__main__':
    main()
