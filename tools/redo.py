import argparse
import logging

from nacl.encoding import HexEncoder

from app.harrie5.modules.dbget import DBGetConfig
from app.harrie5.streams.redo import start
from app.harrie5.config import config
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.cli.logevent import LogEvent
from app.harrie5.modules.dbservice import DatabaseService

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Redo selected vaccinations')

    parser.add_argument('-1', '--first', help='First vaccination (YYYY-MM-DD)', default=None, type=str, required=False)
    parser.add_argument(
        '-2', '--second', help='Second vaccination (YYYY-MM-DD)', default=None, type=str, required=False
    )
    parser.add_argument('-A', '--agb', help='Database identifier', default=None, type=str, required=False)
    parser.add_argument('-a', '--applicator', help='Applicator', default=None, type=str, required=False)
    parser.add_argument(
        '-c',
        '--config',
        metavar='year of birth of vaccinated',
        type=argparse.FileType('r'),
        default='harrie5.conf',
        help='what value should year be?',
    )
    parser.add_argument('-e', '--external', help='UUID', default=None, type=str, required=False)
    parser.add_argument('-g', '--gender', help='Gender', default=None, type=str, required=False)
    parser.add_argument('-i', '--identtype', type=str, help='Identification type used for vaccination')
    parser.add_argument('-l', '--lot', help='Lot number', default=None, type=str, required=False)
    parser.add_argument(
        '-P',
        '--locationpostal',
        help='Postal code digits of vaccination location',
        default=None,
        type=int,
        required=False,
    )
    parser.add_argument('-p', '--postal', help='Postal code digits', default=None, type=int, required=False)
    parser.add_argument('-s', '--selection', help='Selection criterion', default=None, type=int, required=False)
    parser.add_argument('-V', '--version', type=str, help='Vaccination version`')
    parser.add_argument('-v', '--vaccinename', help='Vaccine name', default=None, type=str, required=False)
    parser.add_argument('-y', '--year', help='Year of birth', default=None, type=str, required=False)
    parser.add_argument(
        '--ticket',
        help="Verwijzing naar een ticket in welk kader de inzage of mutatie wordt gedaan.",
        default=None,
        type=str,
        required=False,
    )

    args = parser.parse_args()
    config.read_file(args.config)
    box = config.get_encrypter(RetrieveHSMKey())
    encrypter = lambda x: box.encrypt(x.encode('utf-8'), HexEncoder).decode()

    # Setup logging
    logger = logging.getLogger()  # Get the 'root' logger
    logger.setLevel(getattr(logging, config['main']['loglevel'].upper()))

    try:
        dbconfig = DBGetConfig(
            {
                'external_id': args.external,
                'lot_number': args.lot,
                'vaccine_name': args.vaccinename,
                'applicator': args.applicator,
                'agb_code': args.agb,
                'selection_criterion': args.selection,
                'year_of_birth': args.year,
                'postal_code_digits': args.postal,
                'first_vaccination': args.first,
                'second_vaccination': args.second,
                'gender': args.gender,
                'vaccination_location_postal_code_digits': args.locationpostal,
                'version': args.version,
                'type_of_identification': args.identtype,
            }
        )
        stream = start(dbconfig=dbconfig)

    finally:
        if args.ticket:
            log_event = LogEvent(args, config=config, event_code='090002')
            sql, value_map = log_event.sql(encrypter)
            database_service = DatabaseService(config)
            database_service.execute_query(sql, value_map=value_map)
