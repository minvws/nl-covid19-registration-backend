import time
import traceback
import io
import queue
import logging
from typing import Dict, List, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime

from app.harrie5.config import config


class classproperty: #pylint: disable=invalid-name, too-few-public-methods
    """Decorator that allows us to set a class property getter"""

    def __init__(self, fget):
        self.fget = fget

    def __get__(self, owner_self, owner_cls):
        return self.fget(owner_cls)


class Runtime:
    """Record the runtime of an action"""

    def __init__(self, source: str):
        self._start = time.time_ns()
        self.created_at = datetime.now()
        self.source = source
        self.runtime = 0

    def stop(self) -> None:
        self.runtime = time.time_ns() - self._start

    def values(self) -> Tuple[str, int]:
        return self.source, self.runtime

    def keys(self) -> Tuple[str, str]:
        return 'source', 'runtime'


@dataclass
class Message: #pylint: disable=too-many-instance-attributes
    uuid: str
    payload: str
    error_queue: queue.Queue
    _error: Union[str, None] = None
    exception: Union[str, None] = None
    stage: Union[str, None] = None
    metrics: Dict[str, Runtime] = field(default_factory=dict)
    notification: Union[str, None] = None
    rsa_decrypted: Union[str, None] = None
    ec_decrypted: Union[str, None] = None
    validations: Dict[str, bool] = field(default_factory=dict)

    @property
    def external_id(self) -> str:
        """External message id, uuid was assigned by another system"""
        return self.uuid

    @property
    def fields(self) -> List:
        """The available message fields in RSA decrypted message"""
        if self.rsa_decrypted is not None:
            return self.rsa_decrypted.keys()
        return None

    @property
    def error(self) -> str:
        return self._error

    @error.setter
    def error(self, message: str) -> None:
        """When error is set als retrieve the backtrace and put message in the errorQueue"""
        self._error = message
        with io.StringIO() as trc:
            traceback.print_exc(file=trc)
            self.exception = trc.getvalue()
        if self.error_queue is not None:
            self.error_queue.put(self)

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
        raise AttributeError('Propetry {} not found on {}'.format(name, self.__class__.__name__))

    def validated(self, name: str, value: bool) -> None:
        """Indicate result of validation :name:
        :name: Validator name
        :value: Validator result, True or False
        """
        self.validations[name] = value

    def module_start(self, name: str) -> None:
        """Set start time of module in message metrics
        :name: Name of current module
        """
        self.stage = name
        self.metrics[name] = Runtime(name)

    def module_stop(self, name: str) -> None:
        """Set stop time of module in message metrics
        :name: Name of current module
        """
        self.stage = 'after {}'.format(name)
        self.metrics[name].stop()

    @classproperty
    def config(cls) -> str: #pylint: disable=no-self-argument
        if cls.__name__ not in config.sections():
            msg = 'Could not find section {} in config'.format(cls.__name__)
            logging.error(msg)
            raise Exception(msg)
        return config[cls.__name__]

    @classmethod
    def get_fields(cls, name: str) -> List[str]:
        """Get a list of fieldnames for which a certain action is applicable
        vaccine.get('write_enc_fields') will return a list of fieldnames
        that must be stored encrypted"""

        return [v.strip() for v in cls.config[name].split(',') if v != ''] #pylint: disable=unsubscriptable-object


class Vaccination(Message):
    pass


class VaccinationRedo(Message):
    pass


class AccountRequest(Message):
    pass
