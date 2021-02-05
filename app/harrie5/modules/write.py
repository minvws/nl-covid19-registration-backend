from app.harrie5.model import Message
import logging
import json
import queue
from typing import Union
import psycopg2

from app.harrie5.modules.thread import DBThread
from app.harrie5.config import config


class WriteVaccinations(DBThread):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        # Get fields that should be stored encrypted
        self.fields = cls.getFields('write_fields')
        self.start()

    def process(self, message: Message):
        values = {}
        logging.debug('msg#{} Get fields'.format(message.uuid))
        for field in self.fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value

        logging.debug('msg#{} Write to DB'.format(message.uuid))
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
            except psycopg2.IntegrityError:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed')
            except Exception:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db')
            else:
                # commit the inserts
                self.connection.commit()

class WriteUpdateVaccinations(WriteVaccinations):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        # Get fields that should be stored encrypted
        self.fields = cls.getFields('write_fields')
        self.start()
    
    def process(self, message: Message):
        values = {}
        logging.debug('msg#{} Get fields'.format(message.uuid))
        for field in self.fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value

        values['version'] = config['main']['version']

        logging.debug('msg#{} Write to DB'.format(message.uuid))
        with self.connection.cursor() as cursor:
            # All empty fields should not be updated
            for field in values.keys():
                if not values[field]:
                    del(values[field])
            # create a comma seperated list of fieldnames
            fieldnames = ', '.join(values)
            # create a values placeholder with a bunsh of '%s' strings
            fieldvalues = ', '.join(['%s'] * len(values))
            # merge values and names
            fieldnamesandvalues = ', '.join(f"{name} = %({name})s" for name in values)
            # get identifier.
            values['uuid'] = message.uuid
            # format the SQL statement
            sql = 'UPDATE {} SET ({}) WHERE external_id=%(uuid)s;'
            sql = sql.format('vaccinations', fieldnamesandvalues)

            try:
                cursor.execute(sql, values)
            except Exception:
                self.connection.rollback()
                raise Exception('ERROR: While updating data in backend_db')
            else:
                # commit the inserts
                self.connection.commit()

class WriteAccountRequests(DBThread):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        # Get fields that should be stored encrypted
        self.fields = cls.getFields('write_fields')
        self.start()

    def process(self, message: Message):
        values = {}
        logging.debug('msg#{} Get fields'.format(message.uuid))

        # Is this not so nice? please improve. prio = low
        values['request_data'] = json.dumps(message.ec_decrypted)
        values['external_id'] = message.uuid

        logging.debug('msg#{} Write to DB'.format(message.uuid))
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
            except psycopg2.IntegrityError:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed')
            except Exception:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db')
            else:
                # commit the inserts
                self.connection.commit()


class WriteMetrics(DBThread):
    def __init__(self, cls: Message, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        # TODO: Do i need the class in metrics? And the outqueue?
        self.cls = cls
        self.start()

    def process(self, message):
        logging.debug('msg#{} Write metrics to DB'.format(message.uuid))
        with self.connection.cursor() as cursor:
            try:
                # insert the metrics
                # fmt: off
                metricSql = (
                    'INSERT INTO processing_metrics '
                    '(source, runtime) '
                    'VALUES (%s, %s);'
                )
                # fmt: on
                # insert all of them
                for k, v in message.metrics.items():
                    cursor.execute(metricSql, tuple(v.values()))
            except psycopg2.IntegrityError:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed')
            except Exception:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db')
            else:
                # commit the inserts
                self.connection.commit()
