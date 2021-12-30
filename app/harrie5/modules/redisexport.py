import logging
from typing import Union
import queue
import json
import redis

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.models.databasecollection import DatabaseCollection
from app.harrie5.models.databaserow import DatabaseRow
from app.harrie5.modules.thread import DBThread
from app.harrie5.config import config
from app.harrie5.services.encryption.encryption_service import EncryptionService
from app.harrie5.utils.vaccinebatches import ChargeNumberService

class RedisExport(DBThread):
    # pylint: disable=too-many-instance-attributes
    # pylint: disable=too-many-arguments
    def __init__(self,
            cls: DatabaseCollection,
            error_queue: Union[queue.Queue, None],
            in_queue: Union[queue.Queue, None] = None
            ):
        super().__init__(in_queue=in_queue, error_queue=error_queue)
        self.cls = cls
        self.charge_number_service = ChargeNumberService()
        self.encryption_service = EncryptionService()
        self.key_id, self.pub_key = RetrieveHSMKey().retrieve_rawkey(filename="redis_export_public_key")

        if config['Redis'].getboolean('ssl_enabled') is True:
            self.redis_connection = redis.Redis(
                decode_responses=True,
                host=config['Redis']['host'],
                port=config['Redis']['port'],
                ssl=True,
                ssl_keyfile=config['Redis']['ssl_keyfile'],
                ssl_certfile=config['Redis']['ssl_certfile'],
                ssl_cert_reqs=config['Redis']['ssl_cert_reqs'],
                ssl_ca_certs=config['Redis']['ssl_ca_certs'])
        else:
            self.redis_connection = redis.Redis(
                host=config['Redis']['host'],
                port=config['Redis']['port'])
        self.start()

    def process_entry(self, pipe, entry, decrypted_payload):
        logging.debug("Processing... external_id<%s>", entry['external_id'])
        holder_hash = self.create_hash(decrypted_payload, "holder")
        events_hash = self.create_hash(decrypted_payload, "events")
        digest_hash = self.create_hash(decrypted_payload, "digests")
        redis_event = self.to_redis_event(entry)
        redis_holder = self.to_redis_holder(decrypted_payload)
        redis_event_encrypted = self.encryption_service.encrypt_with_pubkey(self.pub_key, redis_event)
        redis_holder_encrypted = self.encryption_service.encrypt_with_pubkey(self.pub_key, redis_holder)
        pipe.set(holder_hash, redis_holder_encrypted)
        digests = self.redis_connection.smembers(digest_hash)
        logging.debug("added holder: %s", holder_hash)
        if not digests.__contains__(entry['digest']):
            pipe.sadd(events_hash, redis_event_encrypted)
            pipe.sadd(digest_hash, entry['digest'])
            logging.debug("added event: %s", events_hash)
            logging.debug("added digest: %s", digest_hash)

    def validate_entry(self, decrypted_payload):
        # Birth dates can be shorter
        # TODO FIX THIS
        if len(decrypted_payload['date_of_birth']) != 10:
            logging.debug("Unable to log entry to redis because date doesn't match yyyy-mm-dd: %s",
                          decrypted_payload['date_of_birth'])
        #    return False

        if "firstname" not in decrypted_payload:
            logging.debug("Entry is missing firstname")
            return False

        if "infix" not in decrypted_payload:
            logging.debug("Entry is missing infix")
            return False

        if "surname" not in decrypted_payload:
            logging.debug("Entry is missing surname")
            return False

        return True

    def process(self, message: DatabaseRow):
        message_as_dict = message.as_dict()
        pipe = self.redis_connection.pipeline()
        pipe_count = 0
        for external_id in message_as_dict:
            decrypted_payload = self.encryption_service.decrypt(message_as_dict[external_id]['payload'])
            if not self.validate_entry(decrypted_payload):
                continue
            message_as_dict[external_id]['external_id'] = external_id
            self.process_entry(pipe, message_as_dict[external_id], decrypted_payload)
            pipe_count += 1
            if pipe_count > 1000:
                pipe.execute()
                pipe_count = 0
        pipe.execute()

    def create_hash(self, decrypted_payload, hash_type):
        # Fix Dutch that are year only
        if len(decrypted_payload['date_of_birth']) == 10:
            day_of_birth = decrypted_payload['date_of_birth'][8:]
        else:
            day_of_birth = 'XX'

        hash_source = "{}-{}-{}-{}".format(
            decrypted_payload['bsn'],
            decrypted_payload['firstname'],
            decrypted_payload['surname'],
            day_of_birth
        )
        prefix = ""
        if config['vaccinations_export']['hash_prefix'] != '':
            prefix = config['vaccinations_export']['hash_prefix'] + ":"
        hash_string = prefix + self.encryption_service.get_cc_identity_hash(hash_source) + ":" + hash_type
        return hash_string.lower()

    def to_redis_holder(self, decrypted_payload):
        vaccination_data = {"protocolVersion": "3.0",
                            "providerIdentifier": config['vaccinations_export']['provider_identifier'],
                            "status": "complete",  # This refers to the data-completeness, not vaccination status.
                            "holder": {"bsn": decrypted_payload['bsn'],
                                       "firstName": decrypted_payload['firstname'],
                                       "infix": decrypted_payload.get('infix', ''),
                                       "lastName": decrypted_payload['surname'],
                                       "birthDate": decrypted_payload['date_of_birth']
                                       }
                            }
        return json.dumps(vaccination_data)

    def to_redis_event(self, vaccination):
        vaccination_date = None
        if 'first_vaccination' in vaccination and vaccination['first_vaccination'] is not None:
            vaccination_date = vaccination['first_vaccination'].strftime("%Y-%m-%d")
        elif 'second_vaccination' in vaccination and vaccination['second_vaccination'] is not None:
            vaccination_date = vaccination['second_vaccination'].strftime("%Y-%m-%d")
        else:
            vaccination_date = vaccination['additional_vaccination'].strftime("%Y-%m-%d")

        hpk_code = self.charge_number_service.get_hpk_code(vaccination['lot_number'])
        vaccination_data = {"type": "vaccination",
                            "unique": vaccination['external_id'],
                            "isSpecimen": config['vaccinations_export'].getboolean('is_specimen'),
                            "vaccination": {"date": vaccination_date,
                                            "hpkCode": hpk_code,
                                            "type": None,
                                            "manufacturer": None,
                                            "brand": None,
                                            "completedByMedicalStatement": None,
                                            "country": "NLD",
                                            "doseNumber": None,
                                            "totalDoses": None,
                                            }
                            }
        return json.dumps(vaccination_data)
