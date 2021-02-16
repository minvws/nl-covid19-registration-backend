def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['type']


def transform(type_of_id):
    return {'type_of_identification': type_of_id}
