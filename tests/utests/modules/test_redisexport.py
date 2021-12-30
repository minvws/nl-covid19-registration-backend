import queue
import uuid
import datetime

from unittest.mock import MagicMock
from app.harrie5.modules.redisexport import RedisExport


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
    "additional_vaccination": datetime.date(2021, 1, 1),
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
 "isSpecimen": true,
 "vaccination": {
"date": "2021-01-01",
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

    RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )

def test_process_entry__when_digest_not_exists(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)

    redis_pipeline_mock = MagicMock()

    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_hash',
        side_effect=["holder_hash","events_hash","digest_hash"])
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.get_hpk_code', return_value=5)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.encrypt_with_pubkey',
        side_effect=["encrypted_event", "encrypted_holder"])
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_cc_identity_hash', return_value="holder_hash")

    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.smembers', return_value=[])

    test_class = RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )

    test_class.process_entry(redis_pipeline_mock, EXPECTED_ENTRY, DECRYPTED_PAYLOAD)

    redis_pipeline_mock.set.assert_called_with("holder_hash:holder", "encrypted_holder")

    redis_pipeline_mock.sadd.assert_has_calls([
        mocker.call("holder_hash:events", "encrypted_event"),
        mocker.call("holder_hash:digests", "digest")
        ])


def test_process_entry__when_digest_exists(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)

    redis_pipeline_mock = MagicMock()

    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_hash',
        side_effect=["holder_hash","events_hash","digest_hash"])
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.get_hpk_code', return_value=5)
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.encrypt_with_pubkey',
        side_effect=["encrypted_event", "encrypted_holder"])
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_cc_identity_hash', return_value="holder_hash")

    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.smembers', return_value=[
        'digest'
    ])

    test_class = RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )

    test_class.process_entry(redis_pipeline_mock, EXPECTED_ENTRY, DECRYPTED_PAYLOAD)

    redis_pipeline_mock.set.assert_called_with("holder_hash:holder", "encrypted_holder")
    redis_pipeline_mock.sadd.assert_not_called()

def test_process__decrypt_message_payload_and_store_encrypted_in_redis(mocker):
    # pylint: disable=no-member
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.ChargeNumberService.__init__', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.__init__', return_value=None)

    redis_pipeline_mock = MagicMock()

    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.decrypt', return_value=DECRYPTED_PAYLOAD)
    mocker.patch('app.harrie5.modules.redisexport.RedisExport.process_entry', return_value=None)
    mocker.patch('app.harrie5.modules.redisexport.redis.Redis.pipeline', return_value=redis_pipeline_mock)


    test_class = RedisExport(
        ExportClass,
        queue.Queue(),
        queue.Queue()
        )
    test_class.process(ExportClass(uuid.uuid4(), queue.Queue()))

    # #Assert create redis pipeline
    RedisExport.process_entry.assert_called_with(redis_pipeline_mock, EXPECTED_ENTRY, DECRYPTED_PAYLOAD)

    # #Assert set redis key value in pipeline and execute
    redis_pipeline_mock.execute.assert_called_with()
