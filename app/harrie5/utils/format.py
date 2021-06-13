
import logging
from typing import Union

import nacl.hash
from nacl.encoding import Base64Encoder
from app.harrie5.config import config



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

def compute_identity_hash(patient_bsn, date_of_birth, surname=""):
    salt = config['DEFAULT']['dossier_salt'].encode()
    initial_hash = patient_bsn + date_of_birth + surname
    return nacl.hash.blake2b(
                             initial_hash.encode(),
                             encoder=Base64Encoder,
                             salt=salt
                            ).decode()
