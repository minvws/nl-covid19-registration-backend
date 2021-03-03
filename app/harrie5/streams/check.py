import queue
import time
import argparse
import logging
from typing import Union
from datetime import datetime, timedelta, date
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.write import WriteUpdateExported
from app.harrie5.modules.cleanqueue import CleanQueue
from app.harrie5.modules.dbreader import DatabaseReader
from app.harrie5.modules.errorprinter import ErrorPrinter
from app.harrie5.modules.debug import Debug
from app.harrie5.model import CheckRow
from app.harrie5.config import config
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.model import Message
from app.harrie5.streams._util import monitor_threads, check_threads

def start(stream_args: list):
    parser = argparse.ArgumentParser(prog='Check tool')
    # Non-encrypted query parameters
    parser.add_argument('-m', '--maximum', help='Maximum amount of records', default=42, type=int, required=False)
    parser.add_argument('-X', '--private', help='Use private information', action='store_true')
    parser.add_argument('-XXX', '--showprivate', help='Show private information', action='store_true')
    parser.add_argument('-x', '--checkbsn', help='Check BSN online', action='store_true')
    parser.add_argument(
        '-u', '--uncheckedrecords', help='only unchecked records', default=None, type=str, required=False
    )
    parser.add_argument('-U', '--updatevalided', help='Update validated (needs -x explicitly set)', action='store_true')
    parser.add_argument('-E', '--exported', help='Only return exported records', action='store_true')
    parser.add_argument('-N', '--notexported', help='Only return non-exported records', action='store_true')
    parser.add_argument('-i', '--id', help='Database identifier', default=None, type=int, required=False)
    parser.add_argument('--idfromfile', help='Database identifier', default=None, type=str, required=False)
    parser.add_argument('-e', '--external', help='UUID', default=None, type=str, required=False)
    parser.add_argument('-l', '--lot', help='Lot number', default=None, type=str, required=False)
    parser.add_argument('-v', '--vaccinename', help='Vaccine name', default=None, type=str, required=False)
    parser.add_argument('-a', '--applicator', help='Applicator', default=None, type=str, required=False)
    parser.add_argument('-A', '--agb', help='Database identifier', default=None, type=str, required=False)
    parser.add_argument('-s', '--selection', help='Selection criterion', default=None, type=int, required=False)
    parser.add_argument('-y', '--year', help='Year of birth', default=None, type=str, required=False)
    parser.add_argument('-p', '--postal', help='Postal code digits', default=None, type=int, required=False)
    parser.add_argument('-1', '--first', help='First vaccination (YYYY-MM-DD)', default=None, type=str, required=False)
    parser.add_argument(
        '-2', '--second', help='Second vaccination (YYYY-MM-DD)', default=None, type=str, required=False
    )
    parser.add_argument('-g', '--gender', help='Gender', default=None, type=str, required=False)
    parser.add_argument(
        '-P',
        '--locationpostal',
        help='Postal code digits of vaccination location',
        default=None,
        type=int,
        required=False,
    )
    parser.add_argument('-C', '--city', help='City', default=None, type=str, required=False)
    parser.add_argument('-r', '--region', help='Region', default=None, type=str, required=False)
    parser.add_argument('-I', '--identification', help='Type of identification', default=None, type=str, required=False)
    parser.add_argument('-R', '--registrant', help='Email of the registrant', default=None, type=str, required=False)
    # Decrypted fields
    parser.add_argument('-b', '--bsn', help='BSN (decrypted) will be read from input', action='store_true')
    parser.add_argument('-z', '--zorgnummer', help='Zorgnummer (decrypted)', action='store_true')
    parser.add_argument(
        '-V',
        '--dateofvaccination',
        help='Date of vaccination (YYYY-MM-DD) (decrypted)',
        default=None,
        type=str,
        required=False,
    )
    parser.add_argument(
        '-B', '--dateofbirth', help='Date of birth (YYYY-MM-DD) (decrypted)', default=None, type=str, required=False
    )
    parser.add_argument('-n', '--note', help='Note (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-S', '--surname', help='Surname (decrypted)', default=None, type=str, required=False)
    parser.add_argument('-L', '--location', help='Location (decrypted)', default=None, type=str, required=False)
    args = parser.parse_args(stream_args)

    exported = True if args.exported else (False if args.notexported else None)
    showprivate = bool(args.showprivate)
    private = bool(args.private) or showprivate

    checkbsn = bool(args.checkbsn)
    updatevalided = bool(args.updatevalided)

    search = {}
    decrypted_search = {}

    searchlist = {
        "id": "id",
        "external_id": "external",
        "lot_number": "lot",
        "vaccine_name": "vaccinename",
        "applicator": "applicator",
        "agb_code": "agb",
        "selection_criterion": "selection",
        "year_of_birth": "year",
        "first_vaccination": "first",
        "second_vaccination": "second",
        "gender": "gender",
        "postal_code_digits": "postal",
        "vaccination_location_postal_code_digits": "locationpostal",
        "city": "city",
        "region": "region",
        "type_of_identification": "identification",
        "validated": "uncheckedrecords",
    }
    decsearchlist = {
        "date_of_vaccination": "dateofvaccination",
        "date_of_birth": "dateofbirth",
        "note": "note",
        "surname": "surname",
        "location": "location",
        "registrant": "registrant",
    }

    # First the specials
    if args.idfromfile:
        search["id"] = tuple([x.rstrip() for x in open(args.idfromfile, "r").readlines()])
    if args.bsn:
        decrypted_search["bsn"] = input('Please enter BSN: ')
    if args.zorgnummer:
        decrypted_search["zorgnummer"] = input('Please enter zorgnummer: ')

    # Now the normals
    for key in searchlist:
        value = getattr(args, searchlist[key], None)
        if value:
            search[key] = value
    for key in decsearchlist:
        value = getattr(args, decsearchlist[key], None)
        if value:
            decrypted_search[key] = value

    logging.warning(
        "Tools/check started in %s mode with search %s and private_search %s",
        "private" if private else "unprivileged",
        str(search),
        str(decrypted_search.keys()),
    )

    if showprivate:
        logging.warning("Tools/check showing private data.")
    # ---

    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue()
    received_queue = queue.Queue()
    decrypted_queue = queue.Queue()

    search = CheckRow.clean_search(search)

    # Now setup threads
    threads_to_monitor = [
        DatabaseReader(CheckRow, error_queue, received_queue, [search, args.maximum + 1, exported]),
        Decrypt(CheckRow, received_queue, decrypted_queue, error_queue),
        Debug(CheckRow, decrypted_queue, None, error_queue),
    ]

    threads = [
        ErrorPrinter(error_queue),
    ] + threads_to_monitor

    threads_to_monitor = {t.name: (t, t.__initargs__) for t in threads_to_monitor}  # pylint: disable=no-member
    threads = {t.name: (t, t.__initargs__) for t in threads}  # pylint: disable=no-member

    while check_threads(threads_to_monitor):
        time.sleep(0.5)
