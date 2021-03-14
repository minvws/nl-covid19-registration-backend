

def transformargs():
    """Returns a list of arguments that must be passed to validate.
    Using this construction ensures a validation function only receives
    the data it must validate and nothing else.
    """
    return ['selection_criterion']


def transform(selection_criterion):
    try:
        selection_criterion = int(selection_criterion)
        if selection_criterion not in [1, 2, 3]:
            selection_criterion = None
    except ValueError:
        selection_criterion = None
    return {'selection_criterion': selection_criterion}
