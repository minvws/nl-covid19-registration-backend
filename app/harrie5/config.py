import configparser as __configparser
from typing import Any

import nacl.public
from nacl.encoding import Base64Encoder


class ConfigParser(__configparser.ConfigParser): # pylint: disable=too-many-ancestors

    def get_encrypter(self, hsm: Any):
        _, audit_rawkey = hsm.rawkey_from_file('audit_db_key')
        return nacl.public.SealedBox(
            nacl.public.PublicKey(audit_rawkey, encoder=Base64Encoder)
        )


config = ConfigParser()
