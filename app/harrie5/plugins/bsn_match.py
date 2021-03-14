
def validateargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['bsn', 'bsn_required']


def validate(bsn, bsn_required):
    if bsn != bsn_required:
        raise Exception('BSN does not match required BSN')
    return True
