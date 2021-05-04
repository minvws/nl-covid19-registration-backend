#!/usr/bin/python3
import logging

from argparse import ArgumentParser, FileType

from app.harrie5.services.hsm.hardware_security_module import HarrieCryptoServer
from app.harrie5.config import config


def setup_config():
    parser = ArgumentParser(prog='Harrie5')
    parser.add_argument(
        '-c', '--config', help='Configuration file', default='harrie5.conf', type=FileType('r')
    )
    args, _ = parser.parse_known_args()
    config.read_file(args.config)


def main():
    setup_config()

    logger = logging.getLogger()  # Get the 'root' logger
    logger.setLevel(getattr(logging, config['main']['loglevel'].upper()))

    hcs = HarrieCryptoServer()
    logging.info("Starting HarrieCryptoServer...")
    hcs.run_server()
    logging.info("Quit HarrieCryptoServer.")


if __name__ == "__main__":
    main()
