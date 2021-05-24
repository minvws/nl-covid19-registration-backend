from app.harrie5.plugins.bsn_test_data import bsn_range


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn', 'type']


def validate(bsn, type_of_identification):
    if type_of_identification in ["bsn", "dossier_vaccination"]:
        if bsn not in bsn_range:
            raise Exception('This is NOT a test BSN')
    return True
