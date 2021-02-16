def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    Should be used as last one in the enrich chain
    """
    return ['bsn']


def transform(_bsn):
    ret_dict = {'bsn': None}
    return ret_dict
