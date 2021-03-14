
def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['date_of_vaccination', 'vaccination_number']


def transform(date_of_vaccination, vaccination_number):
    ret_dict = {'first_vaccination': None, 'second_vaccination': None}
    try:
        vacc_num = int(vaccination_number)
        if vacc_num == 1:
            ret_dict['first_vaccination'] = date_of_vaccination
        elif vacc_num == 2:
            ret_dict['second_vaccination'] = date_of_vaccination
        else:
            raise ValueError
        return ret_dict
    except ValueError as error:
        raise ValueError('Vaccination number is not 1 or 2') from error
