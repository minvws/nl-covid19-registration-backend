from typing import List, Tuple

import threading
from functools import lru_cache

import nacl.hash
from nacl.encoding import HexEncoder

from app.harrie5.config import config
from app.harrie5.plugins.hsm import HarrieCrypto
from app.harrie5.config import config

__all__ = [
    'NoSuchKey',
    'RetrieveHSMKey'
]


class NoSuchKey(RuntimeError):
    """
      No key matching the description was found
    """


class RetrieveHSMKey():
    __instance = None

    @staticmethod
    def get_instance():
        if RetrieveHSMKey.__instance is None:
            with threading.Lock():
                if RetrieveHSMKey.__instance is None:
                    RetrieveHSMKey()
        return RetrieveHSMKey.__instance

    def __init__(self):
        if RetrieveHSMKey.__instance is None:
            RetrieveHSMKey.__instance = self
        else:
            raise Exception('Failed to get singleton!')

    def _compute_key_id(self, key: str) -> str:
        """
        Compute the key_id using the provided key.
        returns a hash sum
        """
        return nacl.hash.blake2b(key.encode(), encoder=HexEncoder).decode()

    @lru_cache(maxsize=5)
    def _get_stored_key_from_hsm(self, aes_key_id: str) -> List[str]:
        dbkey = HarrieCrypto().get_aes_key(aes_key_id)
        kid = self._compute_key_id(dbkey)

        if not kid == aes_key_id:
            raise Exception("computed key id and label de not match for label: {}".format(aes_key_id))

        return kid, dbkey

    def rawkey_from_file(self, filename: str,
                         section: str = 'DEFAULT') -> Tuple[str, str]:
        """
        Retrieve key from file defined in config DEFAULT.
        returns the key
        """
        keyfile = config[section][filename]
        try:
            with open(keyfile, 'r') as infile:
                rawkey = infile.read().strip()
        except IOError as io_error:
            raise Exception('Fatal: {} file could not be read. Aborting.'.format(filename), io_error) from io_error

        return self._compute_key_id(rawkey), rawkey

    def retrieve_rawkey(self, key_id: str = None,
                        filename: str = None) -> Tuple[str, str]:
        """
        Retrieve key given the key_id.
        returns the specified key.
        """
        if key_id is None:
            if filename is None:
                raise Exception("no key specifications have been identified to"
                                "retrieve the key. Specify either a key_id or"
                                "filename")
            return self.rawkey_from_file(filename)

        kid, rawkey = self._get_stored_key_from_hsm(key_id)
        return kid, rawkey
