from logging import warning
from typing import List, Tuple

from functools import lru_cache
from codecs import decode, encode
from base64 import b64encode

from nacl.hash import generichash
from nacl.encoding import HexEncoder
from nacl.public import PrivateKey

from app.harrie5.services.hsm.hardware_security_module import HarrieCrypto
from app.harrie5.config import config


def get_key_id_from_private_key(privkey):
    if isinstance(privkey, str):
        privkey = privkey.encode('ASCII')

    if len(privkey) < 50:
        privkey = encode(decode(privkey, 'base64'), 'hex').decode('ASCII')
    pubkey = encode(PrivateKey(privkey, encoder=HexEncoder).public_key._public_key,  # pylint: disable=protected-access
                    'base64').decode('ASCII')
    return get_key_id_from_public_key(pubkey).strip()


def get_key_id_from_public_key(pubkey):
    if isinstance(pubkey, str):
        pubkey = pubkey.encode('ASCII')
    if len(pubkey) < 50:
        pubkey = encode(decode(pubkey, 'base64'), 'hex')
    return generichash(decode(pubkey, 'hex')).decode('ASCII').strip()


class RetrieveHSMKey():
    def __init__(self):
        self.harriecrypto = HarrieCrypto()

    def get_all_keys(self):
        keylist = self._get_stored_keys_from_hsm()
        try:
            key_id, key_str = self.rawkey_from_file()
            if len(key_str) > 63:  # This key is in hex; convert to base64
                key_str = b64encode(decode(key_str, hex))
            keylist[key_id] = key_str
        except IOError:
            warning("Cannot open keyfile %s")
        except KeyError:
            # No ec_priv_key_file is defined
            pass
        return keylist

    def _get_stored_keys_from_hsm(self):
        """
        obtains ec keys from the HSM
        """
        dbkeys = self.harriecrypto.get_aes_keys()
        return dbkeys

    @lru_cache
    def _get_stored_key_from_hsm(self, aes_key_id: str) -> List[str]:
        """
        Obtains an EC key from the HSM based on the aes_key_id given
        """
        dbkey = self.harriecrypto.get_aes_key(aes_key_id)
        kid = get_key_id_from_private_key(dbkey)

        if not kid == aes_key_id:
            raise KeyError("computed key id and label de not match for label: "
                           "{}".format(aes_key_id))

        return kid, dbkey

    def rawkey_from_file(self, filename_ini_value: str = 'ec_priv_key_file',
                         section: str = 'DEFAULT') -> Tuple[str, str]:
        """
        Retrieve key from file defined in config DEFAULT.
        returns the key
        """
        keyfile = config[section][filename_ini_value]
        try:
            with open(keyfile, 'r') as infile:
                rawkey = infile.read().strip()
        except IOError as error:
            raise IOError('Fatal: {} file could not be read. '
                          'Aborting.'.format(keyfile), error) from error

        return get_key_id_from_private_key(rawkey), rawkey

    def retrieve_rawkey(self, key_id: str = None,
                        filename: str = None) -> Tuple[str, str]:
        """
        Retrieve key given the key_id.
        returns the specified key.
        """
        if key_id is None:
            if filename is None:
                raise RuntimeError("no key specifications have been identified"
                                   " to retrieve the key. Specify either a "
                                   "key_id or filename")
            return self.rawkey_from_file(filename)

        kid, rawkey = self._get_stored_key_from_hsm(key_id)
        return kid, rawkey
