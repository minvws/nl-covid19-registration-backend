import argparse
import logging
from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession

publicfields = [
    'date_of_vaccination',
    'lot_number',
    'vaccine_name',
    'vaccination_number',
    'agb_code',
    'rivm_opt_in',
    'doctor_opt_in',
    'vaccination_complete',
    'vaccination_booster',
]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Redo selected vaccinations')

    parser.add_argument(
        '-c',
        '--config',
        metavar='harrie5.conf location',
        type=argparse.FileType('r'),
        default='harrie5.conf',
        help='what is the location config the config?',
    )
    parser.add_argument('-XXX', '--showprivate', help='Show private information', action='store_true')
    parser.add_argument('-i', '--id', help='Dossier id', default=None, type=str, required=False)

    args = parser.parse_args()

    config.read_file(args.config)
    showprivate = bool(args.showprivate)
    searchid = args.id
    if searchid:
        logging.warning(
            "Tools/getdossier started in %s mode limited to %s", "private" if showprivate else "unprivileged", searchid
        )
    else:
        logging.warning("Tools/getdossier started in %s mode", "private" if showprivate else "unprivileged")

    if showprivate:
        logging.warning("Tools/getdossier showing private data.")

    # This is ugly, but does really depend on a loaded config
    from app.harrie5.plugins.zkvi_transform import transform as zkvi_transform

    # Get the list of unsynced dossiers
    session = HarrieSession()
    data = session.get('/dossiers/list/unsynchronised')
    print("Found: %d dossiers" % len(data))

    for dossierid in data:
        if not searchid or dossierid == searchid:
            dossier = zkvi_transform('dossier_vaccination', dossierid, False)
            print("---- [ Dossier {} ] {}".format(dossierid, "-" * 16))
            for field in dossier:
                if not showprivate and field not in publicfields:
                    dossier[field] = '************'
                print("{:<40} | {}".format(field, dossier[field] if dossier[field] else "NULL"))

    logging.warning("Tools/getdossier ended in %s mode ", "private" if showprivate else "unprivileged")
