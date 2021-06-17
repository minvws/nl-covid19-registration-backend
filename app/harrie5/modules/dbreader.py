from typing import Union
import os
import queue
import logging
import psycopg2.extras
import psycopg2
import redis
from app.harrie5.config import config
from app.harrie5.models.databaserow import DatabaseRow
from app.harrie5.models.databasequery import DatabaseQuery
from app.harrie5.models.databasecollection import DatabaseCollection
from app.harrie5.modules.thread import DBThread, SleeperThread, HarrieThread

class DatabaseReader(DBThread, SleeperThread):
    def __init__(self, cls: DatabaseRow,
                 error_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None,
                 query_args: list = ()):
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.query_args = query_args
        self.start()

    def run(self):
        while not self.stop_event.is_set():
            try:
                with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    query = self.cls.sql(*self.query_args)
                    cursor.execute(query)
                    for row_data in cursor.fetchall():
                        row = self.cls.get_dict(row_data)
                        uuid = row.pop(self.cls.uuid_field)
                        message = self.cls(uuid, self.error_queue, row)
                        if message not in self.out_queue.queue:
                            self.out_queue.put(message)
                self.connection.commit()
            except psycopg2.errors.UndefinedColumn as unrecoverable_error:  # pylint: disable=no-member
                logging.error("Unrecoverable exception occurred while selecting: %s", unrecoverable_error)
                os._exit(1)  # pylint: disable=protected-access
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: Failed to select') from error
            if os.getenv("PYTEST_CURRENT_TEST"):
                break
            self.sleep(60)

class DatabaseReaderInput(DBThread):
    # pylint: disable=too-many-arguments
    def __init__(self,
                 cls: Union[DatabaseRow, DatabaseCollection],
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None] = None,
                 result_queue: Union[queue.Queue, None] = None,
                 collection_queue: Union[queue.Queue, None] = None,
                 row_error_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue,set_finished=False)
        self.error_queue = error_queue
        self.result_queue = result_queue
        self.collection_queue = collection_queue
        self.row_error_queue = row_error_queue if row_error_queue else error_queue
        self.cls = cls

        if collection_queue:
            if isinstance(cls, DatabaseCollection):
                raise Exception("Expected class to be a derrivative of the collection model")
            if (not hasattr(cls, "row_class")) or (not cls.row_class):
                raise Exception("Expected a row class to be defined in the collection object")
            self.collection_cls = cls
            self.cls = cls.row_class
        else:
            self.collection_cls = None

        self.start()

    # We specified a more concrete name - pylint: disable=arguments-differ
    def process(self, request: DatabaseQuery):
        try:
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                query_args = request.query_args
                (query, values) = self.cls.sql(*query_args)
                # logging.debug("Query: %s, Values: %s", query, values)
                cursor.execute(query, values)
                rows = []
                for row_data in cursor.fetchall():
                    row = self.cls.get_dict(row_data)
                    uuid = row.pop(self.cls.uuid_field)
                    result = self.cls(
                        uuid,
                        self.row_error_queue,
                        row,
                        request_uuid=request.uuid,
                        collection=(request if self.collection_cls else None)
                    )
                    logging.debug('Created %s#%s', self.cls.__name__, uuid)
                    if self.result_queue:
                        self.result_queue.put(result)
                    rows.append(result)
                if self.collection_queue:
                    request.rows += rows
                    request.set_finished(self.name)
                    logging.debug('Adding to collection queue')
                    self.collection_queue.put(request)
            self.connection.commit()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: Failed to select') from error


class RedisReader(HarrieThread, SleeperThread):
    def __init__(self, cls: DatabaseRow,
                 error_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None,
                 query_args: list = ()):
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.query_args = query_args

        if config['Redis']['ssl_enabled'] is True:
            self.redis_connection = redis.StrictRedis(
                decode_responses=True,
                host=config['Redis']['host'],
                port=config['Redis']['port'],
                ssl=config['Redis']['ssl_enabled'],
                ssl_keyfile=config['Redis']['ssl_keyfile'],
                ssl_certfile=config['Redis']['ssl_certfile'],
                ssl_cert_reqs=config['Redis']['ssl_cert_reqs'],
                ssl_ca_certs=config['Redis']['ssl_ca_certs'])
        else:
            self.redis_connection = redis.Redis(
                host=config['Redis']['host'],
                port=config['Redis']['port'])
        self.start()

    def run(self):
        while not self.stop_event.is_set():
            try:
                encrypted_audit_event = self.redis_connection.lindex(self.cls.redis_read_table, 0)
                if encrypted_audit_event:
                    logging.debug("Received logging event from Redis database")
                    message = self.cls("", self.error_queue)
                    message.encrypted_data = encrypted_audit_event
                    if message not in self.out_queue.queue:
                        self.out_queue.put(message)
            except Exception as error:
                raise Exception('ERROR: Failed to read from Redis DB') from error

            self.sleep(1)
