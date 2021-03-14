from app.harrie5.plugins.bsn_test_data import bsn_range


def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn']


def validate(bsn):
    if bsn in bsn_range:
        raise Exception('This is a test BSN')
    return True
