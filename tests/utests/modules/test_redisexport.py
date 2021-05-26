import queue

from unittest.mock import MagicMock
import uuid

from app.harrie5.modules.redisexport import RedisExport
from app.harrie5.services.encryption.encryption_service import EncryptionService
from app.harrie5.config import config


class ExportClass():
    # pylint: disable=too-few-public-methods
    name = "vaccination_export_job" # Used real job to make sure configuration is present

    def __init__(
        self,
        _uuid,
        error_queue
        ):
        self.error_queue = error_queue
        self.uuid = _uuid

    def as_dict(self):
        return {
                0: EXPECTED_ENTRY
            }

EXPECTED_ENTRY = {
    "key": "value",
    "external_id": '4a8b8898-1404-4912-b9a5-cfd9434198a8',
    "lot_number": "5",
    "payload": "encrypted",
    "digest": "digest"}

DECRYPTED_PAYLOAD = {
    "bsn":"9999",
    "firstname":"firstName",
    "infix":"van der",
    "surname":"AchterName",
    "date_of_birth":"1995-10-26",
}

EXPECTED_VACCINATION = """{
"protocolVersion": "3.0",
 "providerIdentifier": "XXX",
 "status": "complete",
 "holder": {
"firstName": "firstName",
 "infix": "van der",
 "lastName": "AchterName",
 "birthDate": "1995-10-26"},
 "events": [{
"type": "vaccination",
 "unique": "4a8b8898-1404-4912-b9a5-cfd9434198a8",
 "isSpecimen": "True",
 "vaccination": {
"date": null,
 "hpkCode": 5,
 "type": null,
 "manufacturer": null,
 "brand": null,
 "completedByMedicalStatement": null,
 "country": "NLD",
 "doseNumber": 0,
 "totalDoses": null
}}]}""".replace('\n', '')


def test_init__get_pub_key_at_initialisation(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_pubkey', return_value="pub_key")

    RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )

    EncryptionService().get_pubkey.assert_called_with(config['vaccinations_export']['pub_key_endpoint'])

def test_process_entry__when_digest_exists(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_pubkey', return_value="pub_key")

    redis_pipeline_mock = MagicMock()

    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.decrypt', return_value=DECRYPTED_PAYLOAD)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_hash',
        side_effect=["holder_hash","events_hash","digest_hash"])
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.get_hpk_code', return_value=5)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.encrypt_with_pubkey',
        side_effect=["encrypted_event", "encrypted_holder"])

    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.smembers', return_value=[
        b'digest'
    ])

    test_class = RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )

    test_class.process_entry(redis_pipeline_mock, EXPECTED_ENTRY)

    redis_pipeline_mock.set.assert_called_with("holder_hash:holder", "encrypted_holder")

    redis_pipeline_mock.sadd.assert_not_called()


def test_process_entry__when_digest_not_exists(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_pubkey', return_value="pub_key")

    redis_pipeline_mock = MagicMock()

    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.decrypt', return_value=DECRYPTED_PAYLOAD)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_hash',
        side_effect=["holder_hash","events_hash","digest_hash"])
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.get_hpk_code', return_value=5)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.encrypt_with_pubkey',
        side_effect=["encrypted_event", "encrypted_holder"])

    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.smembers', return_value=[])

    test_class = RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )

    test_class.process_entry(redis_pipeline_mock, EXPECTED_ENTRY)

    redis_pipeline_mock.set.assert_called_with("holder_hash:holder", "encrypted_holder")

    redis_pipeline_mock.sadd.assert_has_calls([
        mocker.call("events_hash:events", "encrypted_event"),
        mocker.call("digest_hash:digests", "digest")
        ])


def test_process__decrypt_message_payload_and_store_encrypted_in_redis(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_pubkey', return_value="pub_key")

    redis_pipeline_mock = MagicMock()

    mocker.patch('app.harrie5.modules.redisexport.RedisExport.process_entry', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.pipeline', return_value=redis_pipeline_mock)


    test_class = RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )
    test_class.process(ExportClass(uuid.uuid4(), queue.Queue()))

    # #Assert create redis pipeline
    RedisExport.process_entry.assert_called_with(redis_pipeline_mock, EXPECTED_ENTRY)

    # #Assert set redis key value in pipeline and execute
    redis_pipeline_mock.execute.assert_called_with()
