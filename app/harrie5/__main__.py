#!/bin/env python

import logging
import os
from logging.handlers import SysLogHandler  # noqa: F401
from logging import Formatter
import argparse
import importlib
from typing import List
from app.harrie5.config import config
from app.harrie5.services.hsm.hardware_security_module import HarrieCrypto

class ColorFormatter(logging.Formatter):
    """Logging Formatter to add colors and count warning / errors"""

    grey = "\x1b[38;21m"
    blue = "\u001b[34m"
    yellow = "\x1b[33;21m"
    red = "\x1b[31;21m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"

    def format(self, record):
        log_fmt = self.formats.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)

    def __init__(self, fmt):
        super().__init__()
        self.formats = {
            logging.DEBUG: self.grey + fmt + self.reset,
            logging.INFO: self.blue + fmt + self.reset,
            logging.WARNING: self.yellow + fmt + self.reset,
            logging.ERROR: self.red + fmt + self.reset,
            logging.CRITICAL: self.bold_red + fmt + self.reset
        }

def configure_application():
    parser = argparse.ArgumentParser(prog='Harrie5')
    #  nargs='?' makes the argument optional, in that case the default is used.
    parser.add_argument('stream', help='Stream to start, default=vaccinations', default='vaccinations', nargs='?')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=argparse.FileType('r')
    )
    parser.add_argument(
        '-H', '--streamhelp', help='Print help text for the chosen stream', action='store_true'
    )
    args, mystream_args = parser.parse_known_args()

    if args.streamhelp:
        mystream_args.append("-h")

    config.read_file(args.config)

    # setup logging
    logger = logging.getLogger()  # Get the 'root' logger


    if 'logcolor' in config['main'] and config['main']['logcolor'] == '1':
        color_log = logging.StreamHandler()
        color_log.setLevel(getattr(logging, config['main']['loglevel'].upper()))
        color_log.setFormatter(ColorFormatter(config['main']['logformat']))
        logger.addHandler(color_log)
    else:
        if 'HARRIE_RUNNER' not in os.environ or os.environ['HARRIE_RUNNER'] != "service":
            logging.basicConfig(format='%(levelname)s:%(message)s')
        log_handler = SysLogHandler(facility=SysLogHandler.LOG_DAEMON, address=config['main']['loglocation'])
        log_handler.setFormatter(Formatter(fmt=config['main']['logformat']))
        logger.addHandler(log_handler)

    logger.setLevel(getattr(logging, config['main']['loglevel'].upper()))

    # Some modules tend to spew lots of (possibly private) data
    # We'll set the loglevel to CRITICAL for those.
    logging.getLogger("zeep").setLevel(logging.CRITICAL)
    logging.getLogger("urllib3").setLevel(logging.CRITICAL)
    logging.getLogger("requests").setLevel(logging.CRITICAL)

    #urllib uses warnings instead of the logger sometimes, this should move all warnings to the logger
    logging.captureWarnings(True)

    HarrieCrypto().test_pin_else_die()
    # sanity check requested stream
    streams = available_streams()

    logging.debug('Welcome to Harrie5!')
    #logging.debug("Available streams are: %s", streams)
    if args.stream not in streams:
        raise ValueError(f'Requested stream {args.stream} does not exist. Available streams: {streams}.')

    logging.info("Harrie5 starting stream %s", args.stream)
    return args.stream, mystream_args


def start_stream(stream_name: str, mystream_args: list) -> None:
    # Separated for increased testability.
    # There are many other errors that can occur when importing modules, such as permission errors, missing files
    # and such. As such we keep the ImportError
    try:
        # this is not an fstring due to a talk about somebody creating a webserver in an fstring. Awesome, and in
        # this case let's not go that route with importlib.
        # We're not importing dynamically as we do not want crashing streams to hinder other streams.
        # Streams can be seen as separate applications under the same architecture in a mono repo.
        module = importlib.import_module('app.harrie5.streams.{}'.format(stream_name), 'start')
        module.start(mystream_args)
    except ImportError as error:
        raise Exception(f'Could not import stream {stream_name}.') from error
    # On purpose not the rest of the exceptions are caught to improve traceability in new exceptions.


def available_streams() -> List[str]:
    files = os.listdir('app/harrie5/streams/')
    # plain names of the file list, such as account_request, administrators and vaccinations (and others in the future)
    # To keep the code lean, we expect deployments to be successful, not running introspection and such.
    return [
        f.replace('.py', '') for f in files if not f.startswith('.') and not f.startswith('_') and f.endswith('.py')
    ]

if __name__ == '__main__':
    requested_stream, stream_args = configure_application()  # pylint: disable=invalid-name
    start_stream(stream_name=requested_stream, mystream_args=stream_args)
