import json
import queue
import nacl.hash
import nacl.utils
import nacl.secret
import nacl.public
from nacl.encoding import Base64Encoder, HexEncoder
from app.harrie5.modules.dbwriter import DatabaseWriter, RedisDelete
from app.harrie5.modules.dbreader import RedisReader
from app.harrie5.models.auditevent import AuditEvent
from app.harrie5.config import config

config.read('harrie5.conf')


def rawkey_from_file(filename_ini_value: str = "audit_db_private_key"):
    keyfile = config["DEFAULT"][filename_ini_value]
    with open(keyfile, "r") as infile:
        rawkey = infile.read().strip()

    return rawkey


def create_audit_event(connection):
    box = nacl.public.SealedBox(
        nacl.public.PublicKey(rawkey_from_file("audit_event_public_key"), encoder=Base64Encoder)
    )
    value = box.encrypt(
        json.dumps(
            {
                "timestamp": "2021-06-01T10:03:54+0000",
                "data": {
                    "event_code": "060001",
                    "activity_code": "[oid],Coronacheck.nl,060001,'Inzage in vaccinaties door gevaccineerde'",
                    "relation": "onbekend",
                    "hash": "",
                    "role": "05",
                    "action": "Inzage",
                    "action_code": "READ",
                    "source": "prod/inge-7",
                    "authorization": "Digid",
                    "consent_profile": "Geen bijzonderheden",
                    "allowed_admin_view": False,
                    "access_control": "TFTF",
                    "data": 99,
                    "bsn": "000000012",
                    "date_of_birth": "1970-01-01",
                    "surname": "test-surname",
                },
            }
        ).encode(),
        encoder=Base64Encoder,
    )

    connection.lpush("audit_trail", value.decode())


def decrypt_audit_trail_request(value):
    box = nacl.public.SealedBox(nacl.public.PrivateKey(rawkey_from_file("audit_db_private_key"), encoder=Base64Encoder))
    return box.decrypt(value, encoder=HexEncoder)


# pylint: disable=too-many-locals
# pylint: disable=too-many-statements
def test_redis_audit_event(backend_db, redis_connection, wait):

    with backend_db.cursor() as cursor:
        sql = "DELETE FROM public.audit_trails"
        cursor.execute(sql)

    # Create test event
    create_audit_event(redis_connection)

    queue_limit = int(config['main']['queuelimit'])

    # All jobs with errors
    error_queue = queue.Queue()

    # All audit events from redis
    audit_events_redis = queue.Queue()

    # All audit events that been written to backend_db
    written_audit_events = queue.Queue(queue_limit)

    # Get events from Redis DB
    thread = RedisReader(AuditEvent, error_queue, audit_events_redis)
    wait(1)
    assert error_queue.empty()
    assert not audit_events_redis.empty()
    thread.stop()

    # Write audit trails to backend DB
    thread = DatabaseWriter(AuditEvent, error_queue, audit_events_redis, written_audit_events)
    wait(2)
    assert error_queue.empty()
    assert not written_audit_events.empty()
    thread.stop()

    # Remove events from Redis DB
    thread = RedisDelete(AuditEvent, error_queue, written_audit_events)
    wait(1)
    assert error_queue.empty()
    thread.stop()

    # redis audit trails should be empty
    assert not redis_connection.lindex("audit_trail", 0)

    table_columns = [
        "id",
        "request",
        "created_at",
        "bsn_external",
        "event_code",
        "action_code",
        "allowed_admin_view",
        "failed",
        "log_time",
    ]

    # There should be a new audit trail
    with backend_db.cursor() as cursor:
        sql = "SELECT {} FROM public.audit_trails".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert results

        audit_trail = results[0]
        assert audit_trail

        request = audit_trail[1]
        created_at = audit_trail[2]
        bsn_external = audit_trail[3]
        event_code = audit_trail[4]
        action_code = audit_trail[5]
        allowed_admin_view = audit_trail[6]
        failed = audit_trail[7]
        log_time = audit_trail[8]

        assert request
        decrypted_request = json.loads(decrypt_audit_trail_request(request))
        assert decrypted_request["relation"] == "onbekend"
        assert not decrypted_request["user"]
        assert not decrypted_request["activity"]
        assert (
            decrypted_request["activity_code"]
            == "[oid],Coronacheck.nl,060001,'Inzage in vaccinaties door gevaccineerde'"
        )
        assert decrypted_request["user_role"] == "05"
        assert decrypted_request["access_control"] == "TFTF"
        assert decrypted_request["consent_profile"] == "Geen bijzonderheden"
        assert decrypted_request["authorization"] == "Digid"
        assert decrypted_request["source"] == "prod/inge-7"
        assert decrypted_request["data"] == 99

        assert created_at
        assert bsn_external
        assert event_code
        assert action_code
        assert not allowed_admin_view
        assert not failed
        assert log_time
