
import logging
from typing import Union


def bsn(value: Union[str, bytes, int]) -> str:
    if isinstance(value, bytes):
        value = value.decode()
    elif isinstance(value, int):
        value = str(value)
    if len(value) > 9:
        logging.error('received BSN of lenght %s', len(value))
        raise TypeError('invalid length of BSN number')

    return '{0!s:>09}'.format(value)  # pre-fill with zero's


def year_of_birth(value: Union[str, bytes, int]) -> str:
    if isinstance(value, bytes):
        value = value.decode()
    elif isinstance(value, int):
        value = str(value)
    if len(value) < 4:
        logging.error('received year of birth of incorrect length %s', len(value))
        raise TypeError('invalid length of year of birth')

    return value[:4]
