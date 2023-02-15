import queue
from typing import List, Union
from .model import Model


class Message(Model):  # pylint: disable=too-many-instance-attributes
    _config_section = "Message"

    def __init__(self, uuid: str, error_queue: queue.Queue, payload: dict, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.uuid = uuid
        self.payload = payload
        self.rsa_decrypted: Union[str, None] = kwargs['rsa_decrypted'] if 'rsa_decrypted' in kwargs else None
        self.ec_decrypted: Union[str, None] = kwargs['ec_decrypted'] if 'ec_decrypted' in kwargs else None

    @property
    def fields(self) -> List:
        """The available message fields in RSA decrypted message"""
        if self.rsa_decrypted is not None:
            return self.rsa_decrypted.keys()
        return None

    @property
    def is_rsa_encrypted(self) -> bool:
        """Indication if message is still RSA encrypted"""
        return self.rsa_decrypted is None

    @property
    def is_ec_encrypted(self) -> bool:
        """Indication if message is still EC encrypted"""
        return self.ec_decrypted is None

    @property
    def source(self) -> str:
        return self.ec_decrypted.get('source', 'unknown')

    @property
    def row_number(self) -> str:
        return self.ec_decrypted.get('row_number', None)

    @property
    def filename(self) -> str:
        return self.ec_decrypted.get('filename', None)

    @property
    def datetime(self) -> str:
        return self.ec_decrypted.get('datetime', None)

    def __getattr__(self, name: str) -> object:
        """Return a message field as property, will automatically get the
        best result
        """
        if self.ec_decrypted is not None:
            # EC decryption was done, look there first
            if name in self.ec_decrypted:
                return self.ec_decrypted[name]
        if self.rsa_decrypted is not None:
            # Not found in ec_decrypted, check rsa_decrypted
            if name in self.rsa_decrypted:
                return self.rsa_decrypted[name].encode()
        if self.payload is not None:
            # Finally check in payload
            if name in self.payload:
                return self.payload[name].encode()
        return super().__getattr__(name)
