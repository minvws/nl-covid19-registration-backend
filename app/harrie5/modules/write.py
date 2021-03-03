import logging
import json
import queue
from typing import Union
import psycopg2

from app.harrie5.model import Message
from app.harrie5.modules.thread import DBThread
from app.harrie5.config import config


class WriteVaccinations(DBThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Get fields that should be stored encrypted
        self.fields = cls.get_fields('write_fields')
        self.start()

    def process(self, message: Message):
        values = {'version': config['main']['version'], 'validated': True}
        logging.debug('msg#%s Get fields', message.uuid)
        for field in self.fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value

        logging.debug('msg#%s Write to DB', message.uuid)
        with self.connection.cursor() as cursor:
            # create a comma seperated list of fieldnames
            fieldnames = ', '.join(values)
            # create a values placeholder with a bunsh of '%s' strings
            fieldvalues = ', '.join(['%s'] * len(values))
            # format the SQL statement
            sql = 'INSERT INTO {} ({}) VALUES ({});'
            sql = sql.format('vaccinations', fieldnames, fieldvalues)
            try:
                cursor.execute(sql, tuple(values.values()))
            except psycopg2.IntegrityError as error:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed') from error
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db') from error
            else:
                # commit the inserts
                self.connection.commit()

class Mark(DBThread):
    def __init__(self, _cls: Message, in_queue: Union[queue.Queue, None],  # pylint: disable=too-many-arguments
                 out_queue: Union[queue.Queue, None], exported_at, recipient, initiator):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.exported_at = exported_at
        self.recipient = recipient
        self.initiator = initiator
        self.start()

    def process(self, message: Message):
        identifiers = message.ids
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    "prepare insertexport as "
                    "INSERT INTO exported(vaccinations_id, exported_at, recipient, initiator) "
                    "VALUES ($1, $2, $3, $4);"
                )
                for identifier in identifiers:
                    cursor.execute(
                        "execute insertexport (%s, %s, %s, %s);", (identifier, self.exported_at,
                                                                   self.recipient, self.initiator)
                    )
            self.connection.commit()
        except Exception as error:  # pylint: disable=broad-except
            self.connection.rollback()
            raise Exception("Marking the exported records as exported failed!", error) from error


class WriteUpdateVaccinations(WriteVaccinations):
    def process(self, message: Message):
        values = {'version': config['main']['version']}
        logging.debug('msg#%s Get fields', message.uuid)
        for field in self.fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value

        logging.debug('msg#%s Write to DB', message.uuid)
        with self.connection.cursor() as cursor:
            # All empty fields should not be updated
            for field in list(values.keys()):
                if not values[field]:
                    del values[field]
            # merge values and names
            fieldnamesandvalues = ', '.join(f"{name} = %({name})s" for name in values)
            # get identifier.
            values['uuid'] = message.uuid
            # format the SQL statement
            sql = 'UPDATE {} SET {} WHERE external_id=%(uuid)s;'
            sql = sql.format('vaccinations', fieldnamesandvalues)

            try:
                cursor.execute(sql, values)
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: While updating data in backend_db') from error
            else:
                # commit the inserts
                self.connection.commit()


class WriteAccountRequests(DBThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Get fields that should be stored encrypted
        self.fields = cls.get_fields('write_fields')
        self.start()

    def process(self, message: Message):
        values = {}
        logging.debug('msg#%s Get fields', message.uuid)

        # Is this not so nice? please improve. prio = low
        values['request_data'] = json.dumps(message.ec_decrypted)
        values['external_id'] = message.uuid

        logging.debug('msg#%s Write to DB', message.uuid)
        with self.connection.cursor() as cursor:
            # create a comma seperated list of fieldnames
            fieldnames = ', '.join(values)
            # create a values placeholder with a bunsh of '%s' strings
            fieldvalues = ', '.join(['%s'] * len(values))
            # format the SQL statement
            sql = 'INSERT INTO {} ({}) VALUES ({});'
            sql = sql.format('account_requests', fieldnames, fieldvalues)
            try:
                cursor.execute(sql, tuple(values.values()))
            except psycopg2.IntegrityError as error:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed') from error
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db') from error
            else:
                # commit the inserts
                self.connection.commit()


class WriteMetrics(DBThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        self.cls = cls
        self.start()

    def process(self, message):
        logging.debug('msg#%s Write metrics to DB', message.uuid)
        with self.connection.cursor() as cursor:
            try:
                # insert the metrics
                # fmt: off
                metric_sql = (
                    'INSERT INTO processing_metrics '
                    '(source, runtime) '
                    'VALUES (%s, %s);'
                )
                # fmt: on
                # insert all of them
                for _, metric in message.metrics.items():
                    cursor.execute(metric_sql, tuple(metric.values()))
            except psycopg2.IntegrityError as error:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed') from error
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db') from error
            else:
                # commit the inserts
                self.connection.commit()
