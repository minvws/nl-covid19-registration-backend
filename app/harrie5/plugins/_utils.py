import logging


def format_bsn(bsn: str) -> str:
    if len(bsn) > 9:
        logging.error(f'received BSN of lenght {len(bsn)}')
        raise TypeError('invalid length of BSN number')

    return '{0!s:>09}'.format(bsn)  # pre-fill with zero's


def format_year_of_birth(yob: str) -> str:
    if len(yob) < 4:
        logging.error(f'received year of birth of incorrect length {len(yob)}')
        raise TypeError('invalid length of year of birth')

    return yob[:4]
