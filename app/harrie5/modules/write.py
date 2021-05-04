import logging
import json
import queue
from typing import Union

import psycopg2
import nacl.hash
import nacl.secret
from nacl.encoding import Base64Encoder

from app.harrie5.models.message import Message
from app.harrie5.modules.thread import DBThread
from app.harrie5.services.hsm import RetrieveHSMKey
from app.harrie5.config import config


class WriteVaccinations(DBThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue, out_queue)
        # Get fields that should be stored encrypted
        self.fields = cls.get_fields('write_fields')
        self.app_name = config['DEFAULT']['app_name']
        self.keyid, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='dossier_db_key')
        self.key = nacl.public.PublicKey(rawkey, encoder=Base64Encoder)
        self.box = nacl.public.SealedBox(self.key)

        self.start()

    def _write_to_db(self, uuid, table_name, value_map):
        logging.debug('msg#%s Write to DB', uuid)
        with self.connection.cursor() as cursor:
            # create a comma seperated list of fieldnames
            fieldnames = ', '.join(value_map)
            # create a values placeholder with a bunsh of '%s' strings
            fieldvalues = ', '.join(['%s'] * len(value_map))
            # format the SQL statement
            sql = 'INSERT INTO {} ({}) VALUES ({});'
            sql = sql.format(table_name, fieldnames, fieldvalues)
            try:
                cursor.execute(sql, tuple(value_map.values()))
            except psycopg2.IntegrityError as error:
                self.connection.rollback()
                raise Exception('ERROR: Duplicate digest, already processed') from error
            except Exception as error:
                self.connection.rollback()
                raise Exception('ERROR: While inserting data in backend_db') from error
            else:
                # commit the inserts
                self.connection.commit()

    def _write_vaccinations(self, message: Message):
        values = {
            'version': config['main']['version'],
            'validated': True
        }
        logging.debug('msg#%s Get fields', message.uuid)
        for field in self.fields:
            value = getattr(message, field, '')
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value

        self._write_to_db(message.external_id, 'vaccinations', values)

    def _compute_dossier_key(self, bsn, date_of_birth, surname):
        salt = config['DEFAULT']['dossier_salt'].encode()
        initial_hash = bsn + date_of_birth + surname
        return nacl.hash.blake2b(
                                 initial_hash.encode(),
                                 encoder=Base64Encoder,
                                 salt=salt
                                )

    #TODO: fix seperation of concerns issue in refactored harrie5
    def _encrypt(self, value: str):
        return self.box.encrypt(value.encode(), encoder=Base64Encoder).decode()

    def _write_vaccination_dossiers(self, message):
        key = self._compute_dossier_key(message.bsn, message.date_of_birth, message.surname).decode()
        health_declaration_notes = message.health_declaration_notes if message.health_declaration_notes else ''
        values = {
            'bsn_external': key, # hash of: bsn, year of birth, last name, salt
            'vaccine_name': message.vaccine_name,
            'lot_number': message.lot_number,
            'first_vaccination': message.first_vaccination,
            'second_vaccination': message.second_vaccination,
            'note': self._encrypt(health_declaration_notes),
        }
        self._write_to_db(message.external_id, 'dossiers', values)

    def process(self, message: Message):
        self._write_vaccinations(message)
        if self.app_name == 'ZKVI' and message.type_of_identification == 'dossier_vaccination':
            self._write_vaccination_dossiers(message)

class WriteUpdateVaccinations(WriteVaccinations):
    def process(self, message: Message):
        values = {
            'version': config['main']['version']
        }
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
        del message.ec_decrypted['bsn']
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
