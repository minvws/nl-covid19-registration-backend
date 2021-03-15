import re

# Test your regex at: https://regex101.com/
getdigits = re.compile(r'(?P<digits>[1-9][0-9]{3}) *?[A-Za-z]{2}')


def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['postal_code']


def transform(postal_code):
    ret_dict = {'postal_code_digits': None}
    if len(postal_code) != 0:
        if isinstance(postal_code, bytes):
            postal_code = postal_code.decode()
        if match := getdigits.match(postal_code):
            ret_dict['postal_code_digits'] = int(match['digits'])
        else:
            raise ValueError('Postal Code: could not extract digits from postal code.')
    return ret_dict
