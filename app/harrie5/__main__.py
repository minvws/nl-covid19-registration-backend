#!/bin/env python

import logging
import os
from logging.handlers import SysLogHandler  # noqa: F401
from logging import Formatter
from app.harrie5.config import config
import argparse
import importlib
from typing import List


def configure_application():
    parser = argparse.ArgumentParser(prog='Harrie5')
    #  nargs='?' makes the argument optional, in that case the default is used.
    parser.add_argument('stream', help='Stream to start, default=vaccinations', default='vaccinations', nargs='?')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument('--message', help='Process only message with uuid <value>')

    # TODO: BSN is not yet handled anywhere
    # The idea was that it will handle 1 message, only for that exact BSN. Intended for diagnosis only.
    parser.add_argument('--bsn', help='message should contain bsn <value>' 'only in combination with --message')
    args = parser.parse_args()

    if args.bsn is not None and args.message is None:
        parser.error('--bsn requires --message.')

    config.read_file(args.config)

    # setup logging
    logger = logging.getLogger()  # Get the 'root' logger
    logging.basicConfig(format='%(levelname)s:%(message)s')
    logger.setLevel(getattr(logging, config['main']['loglevel'].upper()))
    logHandler = SysLogHandler(facility=SysLogHandler.LOG_DAEMON, address=config['main']['loglocation'])
    logger.addHandler(logHandler)

    logHandler.setFormatter(Formatter(fmt=config['main']['logformat']))

    # Some modules tend to spew lots of (possibly private) data
    # We'll set the loglevel to CRITICAL for those.
    logging.getLogger("zeep").setLevel(logging.CRITICAL)
    logging.getLogger("urllib3").setLevel(logging.CRITICAL)
    logging.getLogger("requests").setLevel(logging.CRITICAL)

    # sanity check requested stream
    streams = available_streams()
    logging.debug(f'Available streams are: {streams}')
    if args.stream not in streams:
        raise ValueError(f'Requested stream {args.stream} does not exist. Available streams: {streams}.')

    logging.info(f'Harrie5 starting stream {args.stream}')
    return args.stream


def start_stream(stream_name: str) -> None:
    # Separated for increased testability.
    # There are many other errors that can occur when importing modules, such as permission errors, missing files
    # and such. As such we keep the ImportError
    try:
        # this is not an fstring due to a talk about somebody creating a webserver in an fstring. Awesome, and in
        # this case let's not go that route with importlib.
        # We're not importing dynamically as we do not want crashing streams to hinder other streams.
        # Streams can be seen as separate applications under the same architecture in a mono repo.
        module = importlib.import_module('app.harrie5.streams.{}'.format(stream_name), 'start')
        module.start()
    except ImportError as e:
        raise Exception(f'Could not import stream {stream_name}. Import Exception: {e}.')
    # On purpose not the rest of the exceptions are caught to improve traceability in new exceptions.


def available_streams() -> List[str]:
    files = os.listdir('app/harrie5/streams/')
    # plain names of the file list, such as account_request, administrators and vaccinations (and others in the future)
    # To keep the code lean, we expect deployments to be successful, not running introspection and such.
    return [
        f.replace('.py', '') for f in files if not f.startswith('.') and not f.startswith('_') and f.endswith('.py')
    ]


if __name__ == '__main__':
    logging.debug('Welcome to Harrie5!')
    requested_stream = configure_application()
    start_stream(stream_name=requested_stream)
