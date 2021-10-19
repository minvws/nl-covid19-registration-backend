
def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['vaccination_number_3_booster']


def transform(vaccination_number_3_booster):
    return {
        'booster': vaccination_number_3_booster or False
    }
