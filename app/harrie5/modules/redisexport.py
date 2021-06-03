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
        super().__init__(in_queue=in_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.charge_number_service = ChargeNumberService()
        self.encryption_service = EncryptionService()
        self.key_id, self.pub_key = RetrieveHSMKey().retrieve_rawkey(filename="redis_export_public_key")
        self.redis_connection = redis.Redis(
            host=config['Redis']['host'],
            port=config['Redis']['port'])
        self.start()

    def process_entry(self, pipe, entry):
        decrypted_payload = self.encryption_service.decrypt(entry['payload'])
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
        if not digests.__contains__(str.encode(entry['digest'])):
            pipe.sadd(events_hash, redis_event_encrypted)
            pipe.sadd(digest_hash, entry['digest'])
            logging.debug("added event: %s", events_hash)
            logging.debug("added digest: %s", digest_hash)

    def process(self, message: DatabaseRow):
        message_as_dict = message.as_dict()
        pipe = self.redis_connection.pipeline()
        pipe_count = 0
        for key in message_as_dict:
            self.process_entry(pipe, message_as_dict[key])
            pipe_count += 1
            if pipe_count > 1000:
                pipe.execute()
                pipe_count = 0
        pipe.execute()

    def create_hash(self, decrypted_payload, hash_type):
        hash_source = "{}-{}-{}-{}".format(
            decrypted_payload['bsn'],
            decrypted_payload.get('firstname', ''),
            decrypted_payload['surname'],
            decrypted_payload['date_of_birth']
        )
        return self.encryption_service.get_hash(hash_source) + ":" + hash_type

    def to_redis_holder(self, decrypted_payload):
        vaccination_data = {
                "protocolVersion": "3.0",
                "providerIdentifier": config['vaccinations_export']['provider_identifier'],
                "status": "complete", # This refers to the data-completeness, not vaccination status.
                "holder": {
                    "bsn": decrypted_payload.get('bsn', ''),
                    "firstName": decrypted_payload.get('firstname', ''),
                    "infix": decrypted_payload.get('infix', ''),
                    "lastName": decrypted_payload['surname'],
                    "birthDate": decrypted_payload['date_of_birth'] # ISO 8601
                }
            }
        return json.dumps(vaccination_data)

    def to_redis_event(self, vaccination):
        vaccination_date = None
        dose_number = 0
        if 'first_vaccination' in vaccination and vaccination['first_vaccination'] is not None:
            vaccination_date = vaccination['first_vaccination'].strftime("%Y:%m:%d")
            dose_number = 1
        if 'second_vaccination' in vaccination and vaccination['second_vaccination'] is not None:
            vaccination_date = vaccination['second_vaccination'].strftime("%Y:%m:%d")
            dose_number = 2
        hpk_code = self.charge_number_service.get_hpk_code(vaccination['lot_number'])
        vaccination_data = {
                "type": "vaccination",
                "unique": vaccination['external_id'], #"ee5afb32-3ef5-4fdf-94e3-e61b752dbed9"
                "isSpecimen": config['vaccinations_export']['is_specimen'],
                "vaccination": {
                    "date": vaccination_date,
                    "hpkCode": hpk_code,
                        # If hpkCode is available, type/manufacturer/brand can be left blank.
                    "type": None,
                    "manufacturer": None,
                    "brand": None,
                    "completedByMedicalStatement": None, # Optional wel bij zkvi, eigenlijk wel meesturen.
                    "country": "NLD", # optional iso 3166 3-letter country field,
                                        # will be set to NLD if left out. Can be used if shot was administered abroad
                    "doseNumber": dose_number, # optional, will be based on business rules / brand info if left out
                    "totalDoses": None, # optional, will be based on business rules / brand info if left out
                }
            }
        return json.dumps(vaccination_data)
