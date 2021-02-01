from unittest import TestCase


def transformArgs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    Should be used as last one in the enrich chain
    """
    return ['bsn']


def transform(bsn):
    retDict = {'bsn': None}
    return retDict

