from typing import Union
import queue
import logging

import redis
import psycopg2
from app.harrie5.config import config
from app.harrie5.models.databaserow import DatabaseRow
from app.harrie5.models.databasequery import DatabaseQuery
from app.harrie5.modules.thread import DBThread, HarrieThread

class DatabaseWriter(DBThread):
    def __init__(self,
                 cls: DatabaseRow,
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None] = None,
                 out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, error_queue=error_queue)
        self.cls = cls
        self.start()

    def process(self, message: DatabaseQuery):
        try:
            (query, values) = message.write_sql()
            if not query:
                return
            with self.connection.cursor() as cursor:
                cursor.execute(query, values)
                if hasattr(message, 'write_result'):
                    try:
                        message.write_result = cursor.fetchone()
                    except psycopg2.ProgrammingError as error:
                        # only do this for queries that return data
                        logging.debug(error)
            logging.debug('Wrote %s#%s to the database', self.cls.__name__, message.uuid)
        except Exception as error:
            logging.error(error)
            if hasattr(self.cls, 'write_result'):
                self.cls.write_result = 'Error while writing to the database'
            self.connection.rollback()
            raise Exception('Error while writing to the database') from error
        else:
            self.connection.commit()

class DatabaseUpdateWriter(DBThread):
    def __init__(self,
                 cls: DatabaseRow,
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None] = None,
                 out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, error_queue=error_queue)
        self.cls = cls
        self.select_field_number = None
        index = 0
        for key in cls.find_columns:
            if cls.find_columns[key] == "id":
                self.select_field_number = index
                break
        if self.select_field_number < 0:
            raise Exception("Expected to find a column for the database identifier in the select column list")
        self.start()

    def process(self, message: DatabaseQuery):
        try:
            with self.connection.cursor() as cursor:
                record_id = None
                # Check if the record already exists
                (query, values) = message.find_sql()
                cursor.execute(query, values)
                row_data = cursor.fetchall()
                if len(row_data) > 1:
                    raise Exception("Select query returned multiple records")
                if len(row_data) == 1:
                    record_id = row_data[0][self.select_field_number]

                # If the record does not exist insert it, if the record exists then update it
                if not record_id:
                    (query, values) = message.insert_sql()
                    cursor.execute(query, values)
                    logging.debug('Inserted %s#%s into the database', self.cls.__name__, message.uuid)
                else:
                    (query, values) = message.update_sql(record_id)
                    cursor.execute(query, values)
                    logging.debug('Updated record #%s with new values from %s#%s', record_id, self.cls.__name__, message.uuid)
        except Exception as error:
            logging.error(error)
            self.connection.rollback()
            raise Exception('Creating/updating database record') from error
        else:
            self.connection.commit()

class RedisDelete(HarrieThread):
    def __init__(self, cls: DatabaseRow,
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None] = None,
                 out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue, error_queue=error_queue)
        self.cls = cls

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

    def process(self, message):
        try:
            self.redis_connection.lrem(message.redis_delete_table, 0, message.encrypted_data)
            logging.debug("Deleted audit event from Redis database")
        except Exception as error:
            logging.error(error)
            raise Exception('ERROR: Failed to delete from Redis DB') from error
