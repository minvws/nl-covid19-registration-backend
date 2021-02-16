import json


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    Should be used as last one in the enrich chain
    """
    return ['ec_decrypted']


def transform(ec_decrypted):
    ret_dict = {'jsonblob': json.dumps(ec_decrypted)}
    return ret_dict
