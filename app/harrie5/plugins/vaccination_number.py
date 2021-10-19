
def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['date_of_vaccination', 'vaccination_number']


def transform(date_of_vaccination, vaccination_number):
    ret_dict = {
        'first_vaccination': None,
        'second_vaccination': None,
        'additional_vaccination': None,
        'vaccination_number': 0
    }
    if not vaccination_number:
        raise ValueError('Vaccination number is empty')

    ret_dict['vaccination_number'] = vaccination_number

    vacc_num = int(vaccination_number)
    if vacc_num == 1:
        ret_dict['first_vaccination'] = date_of_vaccination
    elif vacc_num == 2:
        ret_dict['second_vaccination'] = date_of_vaccination
    else:
        ret_dict['additional_vaccination'] = date_of_vaccination
    return ret_dict
