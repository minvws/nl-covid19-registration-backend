#!/bin/env python

import logging
import time
import configparser
import argparse

from .modules.error import Error
from .modules.get import Get
from .modules.decryptsmime import DecryptSMIME
from .modules.decryptec import DecryptEC
from .modukes.enrich import Enrich
from .modules.validate import Validate
from .modules.write import Write
from .modules.notify import Notify
from .modules.administrators import AdminRegistration

from threading import queue

def main():
    parser = argparse.ArgumentParser(prog='Harrie5')
    parser.add_argument('-c', '--config',
                        help='Configuration file',
                        default='harrie5.conf',
                        type=argparse.FileType('r'))
    args = parser.parse_args()
    config = configparser.ConfigParser()
    config.read_file(args.config)
    logging.basicConfig(
        level=getattr(logging, config['main']['loglevel']),
        format=config['main']['logformat'])

    # First setup the needed queues
    queueLimit = config['main']['queuelimit']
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
        Get(errorQueue, receivedQueue, config=config),
        DecryptSMIME(receivedQueue, SMIMEdecryptedQueue, config=config),
        DecryptEC(SMIMEdecryptedQueue, config=config),
        Enrich(ECdecryptedQueue, enrichedQueue, config=config),
        Validate(enrichedQueue, validatedQueue, config=config),
        Write(validatedQueue, writtenQueue, config=config),
        Notify(writtenQueue, notifyErrorQueue, config=config)
    ]
    if config['main'].getboolean('run_admin_reg_thread'):
        # Admin registration can also run standalone, only
        # start it when it is configured.
        threads.append(AdminRegistration(config))
    threads = {t.name: t for t in threads}

    while True:
        time.sleep(1)


if __name__ == '__main__':
    main()
