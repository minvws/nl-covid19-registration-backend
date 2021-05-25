import traceback
import io
import queue
import logging
import json
import sys
from signal import SIGTERM
from typing import Dict, List, Tuple, Union
from datetime import datetime
from os import getpgid, kill

from app.harrie5.config import config
from app.harrie5.modules import worklist
from app.harrie5.exceptions.nosyncexception import NoSyncException
from app.harrie5.exceptions.kamikaze_exception import KamikazeException
from .runtime import Runtime
from .classproperty import classproperty


class Model:
    uuid_field = "external_id"
    _config_section = ""

    @classmethod
    def get_worklist(cls):
        return worklist.get(cls.__name__)

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        self.uuid = uuid
        self.error_queue = error_queue
        self.exception: Union[str, None] = kwargs['exception'] if 'exception' in kwargs else None
        self.exception_obj: Union[Exception, None] = kwargs['exception_obj'] if 'exception_obj' in kwargs else None
        self.stage: Union[str, None] = kwargs['stage'] if 'stage' in kwargs else None
        self.notification: Union[str, None] = kwargs['notification'] if 'notification' in kwargs else None
        self.metrics: Dict[str, Runtime] = kwargs['metrics'] if 'metrics' in kwargs else {}
        self.validations: Dict[str, bool] = kwargs['validations'] if 'validations' in kwargs else {}
        self._error: Union[str, None] = None
        self.worklist = self.get_worklist()
        self.sync = True

    def set_processing(self, thread_name):
        self.worklist.set_processing(self.uuid, thread_name)

    def set_finished(self, thread_name):
        self.worklist.set_finished(self.uuid, thread_name)

    def set_done(self):
        self.worklist.set_done(self.uuid)

    def set_failed(self):
        self.worklist.set_failed(self.uuid)

    def get_busy(self):
        return self.worklist.get_busy(self.uuid)

    def get_failed(self):
        return self.worklist.get_failed(self.uuid)

    @property
    def external_id(self) -> str:
        """External message id, uuid was assigned by another system"""
        return self.uuid

    @property
    def error(self) -> str:
        return self._error

    @error.setter
    def error(self, ex: Exception) -> None:
        """When error is set als retrieve the backtrace and put message in the errorQueue"""
        self._error = str(ex)
        with io.StringIO() as trc:
            traceback.print_exc(file=trc)
            self.exception = trc.getvalue()
            self.exception_obj = ex
        if isinstance(ex, NoSyncException):
            self.sync = False
        if isinstance(ex, KamikazeException):
            if not hasattr(ex, 'die_on_crypto_error') or ex.die_on_crypto_error:
                logging.critical("CRITICAL ERROR: %s", str(ex))
                kill(getpgid(0), SIGTERM)
                sys.exit(1)
        if self.error_queue is not None:
            self.error_queue.put(self)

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
        if cls._config_section not in config.sections():
            msg = 'Could not find section {} in config'.format(cls._config_section)
            logging.error(msg)
            raise Exception(msg)
        return config[cls._config_section]

    @classmethod
    def get_fields(cls, name: str) -> List[str]:
        """Get a list of fieldnames for which a certain action is applicable
        vaccine.get('write_enc_fields') will return a list of fieldnames
        that must be stored encrypted"""

        return [v.strip() for v in cls.config[name].split(',') if v != ''] #pylint: disable=unsubscriptable-object

    def __getattr__(self, name: str) -> object:
        if name == "uuid":
            return self.uuid
        raise AttributeError('Property {} not found on {}'.format(name, self.__class__.__name__))

    def check_permission(self, connection):
        logging.warning("No permission checking function defined for class {}".format(self.__class__.__name__))
        return True
