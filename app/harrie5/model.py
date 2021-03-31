import time
import traceback
import io
import queue
import logging
import json
from typing import Dict, List, Tuple, Union
from datetime import datetime

from app.harrie5.config import config
from app.harrie5.modules import worklist
from app.harrie5.utils import jsonexport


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
        self.stage: Union[str, None] = kwargs['stage'] if 'stage' in kwargs else None
        self.notification: Union[str, None] = kwargs['notification'] if 'notification' in kwargs else None
        self.metrics: Dict[str, Runtime] = kwargs['metrics'] if 'metrics' in kwargs else {}
        self.validations: Dict[str, bool] = kwargs['validations'] if 'validations' in kwargs else {}
        self._error: Union[str, None] = None
        self.worklist = self.get_worklist()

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
    def error(self, message: str) -> None:
        """When error is set als retrieve the backtrace and put message in the errorQueue"""
        self._error = message
        with io.StringIO() as trc:
            traceback.print_exc(file=trc)
            self.exception = trc.getvalue()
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
        raise AttributeError('Propetry {} not found on {}'.format(name, self.__class__.__name__))

    def check_permission(self, connection):
        logging.warning("No permission checking function defined for class {}".format(self.__class__.__name__))
        return True

class DatabaseRow(Model):
    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.row = row
        self.table_columns = ["external_id"]
        self.skip_export = ["external_id"]
        self.collection: DatabaseCollection = kwargs['collection'] if 'collection' in kwargs else None

    @classmethod
    def sql(cls, *args):
        raise Exception("No query defined in model")

    @classmethod
    def get_dict(cls, row_data):
        result = dict(zip(cls.table_columns, row_data))
        return result

    def as_dict(self):
        skip_export = self.__class__.skip_export
        data = {}
        for item in self.row:
            if not item in skip_export:
                data[item] = self.row[item]
        return data

    def __getattr__(self, name: str) -> object:
        if (self.row is not None) and (name in self.row):
            return self.row[name]
        return super().__getattr__(name)

class DatabaseRowWithEncryptedPayload(DatabaseRow):
    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        self.encrypted_fields = kwargs['encrypted_fields'] if 'encrypted_fields' in kwargs else []
        self.decrypted = kwargs['decrypted'] if 'decrypted' in kwargs else None
        self.payload = self.row['payload']
        del row['payload']

    def __getattr__(self, name: str) -> object:
        if self.decrypted is not None:
            if name in self.decrypted:
                return self.decrypted[name]
        try:
            return super().__getattr__(name)
        except AttributeError:
            pass
        if self.payload is not None:
            if name in self.payload:
                return self.payload[name]
        raise AttributeError('Propetry {} not found on {}'.format(name, self.__class__.__name__))

class DatabaseQuery(Model):
    def __init__(self, uuid: str, error_queue: queue.Queue, query_args: list, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.query_args = query_args

class DatabaseLogEntry(Model):
    write_table = None
    write_columns = {}

    def write_sql(self):
        raise Exception("No write SQL statement defined")

class DatabaseCollection(DatabaseQuery):
    def __init__(
        self,
        uuid: str,
        error_queue: queue.Queue,
        rows: list = None,
        row_class: DatabaseRow = None,
        query_args:list = None, **kwargs
    ):
        super().__init__(uuid, error_queue,  query_args, **kwargs)
        self.rows = rows if rows else []
        self.row_class = row_class

    def as_dict(self):
        exported_rows = {}
        for row in self.rows:
            exported_rows[getattr(row, "uuid")] = row.as_dict()
        return exported_rows

class ApiJsonGet(Model):
    get_endpoint = "/"
    uuid_field = "id"
    _config_section = "main"

    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.get_response = get_response

    def __getattr__(self, name: str) -> object:
        if self.get_response is not None:
            if name in self.get_response:
                return self.get_response[name]
        return super().__getattr__(name)

    def write_sql(self):
        raise Exception("No write query defined")

class ApiJsonPost(Model):
    post_endpoint = "/" # Note: including a {} in the post endpoint will insert the UUID (see post module)
    uuid_field = "id"
    _config_section = "main"

    def __init__(self, uuid: str, error_queue: queue.Queue, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.post_response = kwargs["post_response"] if "post_response" in kwargs else None

    def as_json(self, *args):
        if hasattr(self, "as_dict") and callable(self.as_dict):
            return jsonexport.dumps(self.as_dict(*args))
        raise Exception("No data available to POST")

    def write_sql(self):
        raise Exception("No write query defined")

    def __getattr__(self, name: str) -> object:
        if self.post_response is not None:
            if name in self.post_response:
                return self.post_response[name]
        return super().__getattr__(name)


# ---

class Message(Model): #pylint: disable=too-many-instance-attributes
    _config_section = "Message"

    def __init__(self, uuid: str, error_queue: queue.Queue, payload: str, **kwargs):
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


class Vaccination(Message):
    _config_section = "Vaccination"

    def query_log_error(self):
        query = (
            'INSERT INTO failed_registrations'
            '(external_id, failed_at, source, error, exception, payload)'
            'VALUES (%s, %s, %s, %s, %s, %s)'
        )
        values = [
            self.uuid,
            datetime.now(),
            self.stage,
            self.error,
            self.exception,
            json.dumps(self.payload),
        ]
        return query, values


class VaccinationRedo(Message):
    _config_section = "VaccinationRedo"


class AccountRequest(Message):
    _config_section = "AccountRequest"
