import re

# TODO: These regexes are probably not the best way. Works for now.
# FIXME: Anything with at least 4 digits will be accepted!
DAY_OR_MONTH = r'((\d{1,2}[-/\\\.]?){0,2})'
YEAR = r'(?P<year>\d{4})'
getyear = re.compile(DAY_OR_MONTH + YEAR + DAY_OR_MONTH)


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['date_of_birth', 'type']


def transform(birthdate, type_of_identification):
    ret_dict = {}
    if isinstance(birthdate, bytes):
        birthdate = birthdate.decode()

    if not isinstance(birthdate, str):
        birthdate = str(birthdate)

    if match := getyear.match(birthdate):
        ret_dict['year_of_birth'] = int(match['year'])
        print("BIRTHDATE '{}' gives {}".format(birthdate, int(match['year'])))
    elif type_of_identification == "no-opt-in":
        ret_dict['year_of_birth'] = None
        print("BIRTHDATE '{}' gives ERROR!!".format(birthdate))
    else:
        raise ValueError('Year of Birth: Could not extract year from birthdate.')

    return ret_dict
