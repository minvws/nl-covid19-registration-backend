
"""
TODO: Vaccination location is not known yet, make it 0 for now
"""


def transformArgs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return []


def transform():
    return {'vaccination_location_postal_code_digits': 0}
