import datetime
import logging
import json
import queue
import traceback
from typing import Union

import psycopg2
import psycopg2.extras
import nacl.hash
import nacl.secret
from nacl.encoding import Base64Encoder, HexEncoder

from app.harrie5.models.message import Message
from app.harrie5.modules.thread import DBThread
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.config import config
from app.harrie5.utils.format import compute_identity_hash
from app.harrie5.exceptions.duplicatedigest_exception import DuplicateDigestException


# pylint: disable=too-many-instance-attributes
class WriteVaccinations(DBThread):
    def __init__(
        self,
        cls: Message,
        in_queue: Union[queue.Queue, None],
        out_queue: Union[queue.Queue, None] = None,
        out_queue_timeout=None,
    ):
        super().__init__(in_queue=in_queue, out_queue=out_queue, out_queue_timeout=out_queue_timeout)
        # Get fields that should be stored encrypted
        self.fields = cls.get_fields('write_fields')
        self.app_mode = config['DEFAULT']['app_mode']
        self.keyid, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='dossier_db_key')
        self.key = nacl.public.PublicKey(rawkey, encoder=Base64Encoder)
        self.box = nacl.public.SealedBox(self.key)

        self.audit_key_id, audit_rawkey = RetrieveHSMKey().retrieve_rawkey(filename='audit_db_key')
        self.audit_key = nacl.public.PublicKey(audit_rawkey, encoder=Base64Encoder)
        self.audit_box = nacl.public.SealedBox(self.audit_key)
        self.start()

    def _write_to_db(self, uuid, table_name, value_map, returning=False):
        logging.debug('msg#%s Write to DB table %s', uuid, table_name)
        # create a comma separated list of fieldnames
        fieldnames = ', '.join(value_map)
        # create a values placeholder with a bunch of '%s' strings
        fieldvalues = ', '.join(['%s'] * len(value_map))
        # format the SQL statement
        sql = 'INSERT INTO {} ({}) VALUES ({})'
        if returning:
            sql += " RETURNING *"
        sql += ";"

        sql = sql.format(table_name, fieldnames, fieldvalues)
        if table_name == "vaccinations":
            digest_sql = "SELECT id, digest FROM public.vaccinations WHERE digest='{}'".format(  # nosec
                value_map.get("digest")
            )
            if len(self.db.execute_query_to_dict(digest_sql)) > 0:
                logging.warning("Duplicate digest, already processed")
                raise DuplicateDigestException("Duplicate digest, already processed")

        res = self.db.execute_query_to_dict(sql, value_map=tuple(value_map.values()), limit=1)
        if res:
            return res[0]
        return None

    def _write_vaccinations(self, message: Message, returning=False):
        values = {'version': config['main']['version'], 'validated': True}
        logging.debug('msg#%s Get fields', message.uuid)
        for field in self.fields:
            value = getattr(message, field, None)
            # decode bytes
            if isinstance(value, bytes):
                value = value.decode()
            values[field] = value
        return self._write_to_db(message.external_id, 'vaccinations', values, returning)

    # TODO: fix seperation of concerns issue in refactored harrie5
    def _encrypt(self, value: str, encoder=Base64Encoder):
        return self.box.encrypt(value.encode(), encoder=encoder).decode()

    def _encrypt_audit_db(self, value: str, encoder=Base64Encoder):
        return self.audit_box.encrypt(value.encode(), encoder=encoder).decode()

    def _write_vaccination_dossiers(self, message, key):
        log = {
            "user_email": message.registrant,
            "user_name": message.registrant_name,
            "user_role": message.user_role,
            "organisation": message.organisation,
            "admin_email": message.admin_email,
            "admin_name": message.admin_name,
        }
        health_declaration_notes = message.health_declaration_notes if message.health_declaration_notes else ''
        logging.info('Processing dossier: identityhash: %s user info: %s', key, log)
        values = {
            'bsn_external': key,  # hash of: bsn, year of birth, last name, salt
            'vaccine_name': message.vaccine_name,
            'lot_number': message.lot_number,
            'first_vaccination': message.first_vaccination,
            'second_vaccination': message.second_vaccination,
            'note': self._encrypt(health_declaration_notes),
        }
        self._write_to_db(message.external_id, 'dossiers', values)
        data = {"event_code": "010002", "activity": "Aanmaak dossier", "id": None}
        self._write_log(key, message, data)

    def _write_log(self, id_hash, message, data):
        event_code = data['event_code']
        activity = data['activity']
        obj_id = data['id']

        def convert(txt):  # Sometimes things are bytes and json complains
            if isinstance(txt, bytes):
                return str(txt, "utf-8")
            return txt

        oid = config['main']['oid']
        log = {
            "relation": "dokterassistent",
            "user": convert(message.registrant),
            "activity_code": "{},Harrie-5,{},'{}'".format(oid, event_code, activity),
            "user_role": "05",
            "source": f"gebruikersinvoer+{config['DEFAULT']['app_env']}/{config['DEFAULT']['app_name']}",
            "authorization": "uzi-pas/client-cert",
            "consent_profile": "Geen bijzonderheden",
            "access_control": "TTTF",
            "data": {
                "user_email": convert(message.registrant),
                "user_role_text": convert(message.user_role),
                "organisation": convert(message.organisation),
                "admin_email": convert(message.admin_email),
                "admin_name": convert(message.admin_name),
                "user_name": convert(message.registrant_name),
                "activity": activity,
            },
        }
        if obj_id:
            log["data"]["id"] = obj_id
        values = {
            'bsn_external': id_hash,
            'user_email': message.registrant,
            'request': self._encrypt_audit_db(json.dumps(log), HexEncoder),
            'event_code': event_code,
            'action_code': "CREATE",
            'allowed_admin_view': True,
        }
        self._write_to_db(message.external_id, 'audit_trails', values)

    def process(self, message: Message):
        if self.app_mode == 'ZKVI':
            res = self._write_vaccinations(message, True)
            key = compute_identity_hash(message.bsn, message.date_of_birth, message.surname)
            if message.type_of_identification == 'dossier_vaccination':
                self._write_vaccination_dossiers(message, key)
            data = {"event_code": "010003", "activity": "Registratie vaccinatie", "id": res["id"]}
            self._write_log(key, message, data)
        else:
            self._write_vaccinations(message)


class WriteUpdateVaccinations(WriteVaccinations):
    def __init__(
        self,
        cls: Message,
        in_queue: Union[queue.Queue, None],
        out_queue: Union[queue.Queue, None] = None,
        out_queue_timeout=None,
    ):
        self.last_received_at = datetime.datetime.now()
        super().__init__(cls=cls, in_queue=in_queue, out_queue=out_queue, out_queue_timeout=out_queue_timeout)

    def run(self):
        while not self.stop_event.is_set():
            try:
                message = self.in_queue.get(timeout=self.loop_timeout)
                if message == 'stop':
                    self.logging.debug('Stopping')
                    break
                self.last_received_at = datetime.datetime.now()
                self.logging.debug('Processing %s#%s', message.__class__.__name__, message.uuid)
                try:
                    message.module_start(self.name)
                    message.set_processing(self.name)
                    self.process(message)  # pylint: disable=not-callable
                    if self.set_finished:
                        message.set_finished(self.name)
                    message.module_stop(self.name)
                    self.put_on_out_queue(message)
                except DuplicateDigestException as exception:
                    logging.debug("Creating duplicate digest notification")
                    self.generate_notification(exception, message)
                except Exception as exception:  # pylint: disable=broad-except
                    # This catches almost any thread, when we're debugging, print the stacktrace
                    logging.debug(traceback.format_exc())
                    # pylint: disable=line-too-long
                    self.logging.error(
                        "An exception occured while processing %s#%s': %s",
                        message.__class__.__name__,
                        message.uuid,
                        str(exception),
                    )
                    self.generate_notification(exception, message)
                finally:
                    self.in_queue.task_done()
            except queue.Empty:
                pass
            if self.loop_function:
                self.loop_function()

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
        old_vacc_query = "SELECT * FROM vaccinations WHERE external_id=%s;"

        # Select the vaccination to be updated
        old_vacc = self.db.execute_query_to_real_dict(old_vacc_query, value_map=(message.uuid,))[0]
        old_vacc_dict = {}
        old_vacc_dict.update(old_vacc)
        old_vacc_dict.pop('id')

        if self._vaccination_changed(old_vacc_dict, values):
            try:
                self.db.execute_query(sql, value_map=values)
            except Exception as error:
                raise Exception('ERROR: While updating data in backend_db') from error
        else:
            logging.debug(
                'Ran redo for Vaccination#%s but no changes in data were detected. Skipping update call..', message.uuid
            )

    @staticmethod
    def _vaccination_changed(old_vaccination: dict, new_vaccination: dict) -> bool:
        retrieve_hsm = RetrieveHSMKey()
        keyid, rawkey = retrieve_hsm.rawkey_from_file('encrypt_key_file')
        box = nacl.secret.SecretBox(rawkey.encode(), encoder=Base64Encoder)

        # This payload was stringified already in preparation for insertion into the DB
        dict_payload_new_vaccination = json.loads(new_vaccination['payload'])

        old_nonce = Base64Encoder.decode(old_vaccination['payload']['nonce'])
        old_decrypted_json = box.decrypt(old_vaccination['payload']['ctext'], old_nonce, encoder=Base64Encoder).decode()
        new_nonce = Base64Encoder.decode(dict_payload_new_vaccination['nonce'])
        new_decrypted_json = box.decrypt(
            dict_payload_new_vaccination['ctext'], new_nonce, encoder=Base64Encoder
        ).decode()

        if keyid != dict_payload_new_vaccination['keyid']:
            logging.debug(
                'The current encryption key is different from the key that was used to encrypt Vaccination#%s. '
                'Field changes can not be checked. Overwriting old vaccination..',
                dict_payload_new_vaccination['external_id'],
            )
            return True

        if old_decrypted_json != new_decrypted_json:
            return True

        for key, old_value in old_vaccination.items():
            if key not in new_vaccination:
                # Key not found in new set of values. Assume a default value will be set on DB level
                continue
            if old_value != new_vaccination[key]:
                if key in ('payload', 'orig_message'):
                    # The payload is already decrypted and checked above this for loop
                    # The orig message should be skipped since it is never modified
                    continue
                return True
        return False


class WriteAccountRequests(DBThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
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
        # create a comma seperated list of fieldnames
        fieldnames = ', '.join(values)
        # create a values placeholder with a bunsh of '%s' strings
        fieldvalues = ', '.join(['%s'] * len(values))
        # format the SQL statement
        sql = 'INSERT INTO {} ({}) VALUES ({});'
        sql = sql.format('account_requests', fieldnames, fieldvalues)
        try:
            self.db.execute_query(sql, value_map=tuple(values.values()))
        except psycopg2.IntegrityError as error:
            raise Exception('ERROR: Duplicate digest, already processed') from error
        except Exception as error:
            raise Exception('ERROR: While inserting data in backend_db') from error


class WriteMetrics(DBThread):
    def __init__(self, cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.cls = cls
        self.start()

    def process(self, message):
        logging.debug('msg#%s Write metrics to DB', message.uuid)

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
            self.db.execute_query(metric_sql, value_map=tuple(metric.values()))
