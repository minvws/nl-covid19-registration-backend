import queue
import time
import argparse
import sys
from datetime import datetime
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.dbreader import DatabaseReader
from app.harrie5.modules.errorprinter import ErrorPrinter
from app.harrie5.modules.export import CsvWriter, FileWriter, Encrypt
from app.harrie5.modules.write import Mark
from app.harrie5.model import ExportRow, CsvOutput
from app.harrie5.config import config
from app.harrie5.streams._util import check_threads

def start(stream_args: list):  # pylint: disable=too-many-locals
    parser = argparse.ArgumentParser(prog='Create CSV export')
    parser.add_argument('-e', '--encrypt', help='Encrypt the output', action='store_true')
    parser.add_argument(
        '-E', '--certificate', help='Path to an encryption certificate', default=None, type=str, required=False
    )
    parser.add_argument('-i', '--initiator', help='Initiator of the export action', default='not specified',
                        type=str)
    parser.add_argument('-r', '--recipient', help='Recipient of the exported data', default='not specified',
                        type=str)
    parser.add_argument(
        '-o',
        '--output',
        help='File to which the exported data should be written (default: BRBA-B0001-YYYYMMDDhhmm.csv[.smime])', # pylint: disable=line-too-long
        default=None,
        type=str,
        required=False,
    )
    parser.add_argument('-n', '--dpv210', help='Export DPV210 (anonymous data)', action='store_true')
    args = parser.parse_args(stream_args)
    encryption_cert = None  # pylint: disable=invalid-name
    if args.encrypt:
        if args.certificate:
            encryption_cert = args.certificate
        else:
            encryption_cert = config['export']['certificate']
    elif args.certificate:
        print(
            "Error: encryption certificate provided but encryption disabled, please use -E only in combination with -e"
        )
        sys.exit(1)

    exported_at = datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo)

    if args.dpv210:
        default_filename = "AD_B0001_{}.csv{}".format(  # pylint: disable=invalid-name
            exported_at.strftime("%Y%m%d%H%M%S"), ".smime" if encryption_cert else ""
        )
    else:
        default_filename = "BRBA-B0001-{}.csv{}".format(  # pylint: disable=invalid-name
            exported_at.strftime("%Y%m%d%H%M"), ".smime" if encryption_cert else ""
        )

    output_filename = args.output if args.output else default_filename

    # ---

    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue(queue_limit)
    received_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    validated_queue = queue.Queue(queue_limit)
    enriched_queue = queue.Queue(queue_limit)
    encrypted_queue = queue.Queue(queue_limit)
    csv_queue = queue.Queue(queue_limit)
    encrypted_queue = queue.Queue(queue_limit)
    written_queue = queue.Queue(queue_limit)

    # Now setup threads
    threads_to_monitor = [
        DatabaseReader(ExportRow, error_queue, received_queue, [args.dpv210]),
        Decrypt(ExportRow, received_queue, ecdecrypted_queue, error_queue),
        Validate(ExportRow, ecdecrypted_queue, validated_queue),
        Enrich(ExportRow, validated_queue, enriched_queue),
        CsvWriter(ExportRow, CsvOutput, enriched_queue, csv_queue, args.dpv210, exported_at),
    ]

    if encryption_cert:
        threads_to_monitor += [
            Encrypt(CsvOutput, csv_queue, encrypted_queue, encryption_cert),
            FileWriter(CsvOutput, encrypted_queue, written_queue, output_filename)
        ]
    else:
        threads_to_monitor += [
            FileWriter(CsvOutput, csv_queue, written_queue, output_filename)
        ]

    if not args.dpv210:
        threads_to_monitor += [
            Mark(CsvOutput, written_queue, None, exported_at, args.recipient, args.initiator)
        ]

    threads = [
        ErrorPrinter(error_queue),
    ] + threads_to_monitor

    threads_to_monitor = {t.name: (t, t.__initargs__) for t in threads_to_monitor}  # pylint: disable=no-member
    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member

    while check_threads(threads_to_monitor):
        time.sleep(0.5)
