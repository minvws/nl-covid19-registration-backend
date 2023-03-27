import json
import datetime
import subprocess
import queue
import logging
import os
import base64
from uuid import uuid4
import random
import pytest
import nacl.hash
import nacl.utils
import nacl.secret
import nacl.public
from nacl.public import PrivateKey, SealedBox
from nacl.encoding import Base64Encoder, HexEncoder
from app.harrie5.config import config
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.modules.post import Post
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.models.inspectionrequest import InspectionRequest
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.collector import Collector
from app.harrie5.models.inspectionrow import InspectionRow
from app.harrie5.modules.state import SetDone
from app.harrie5.modules.decrypt import Decrypt
from app.harrie5.utils.format import compute_identity_hash

config.read('harrie5.conf')


def rawkey_from_file(filename_ini_value: str = "audit_db_private_key"):
    keyfile = config["DEFAULT"][filename_ini_value]
    with open(keyfile, "r") as infile:
        rawkey = infile.read().strip()

    return rawkey


@pytest.fixture(autouse=True)
def setup_config(mocker, harrie4_session):
    mocker.patch.object(InspectionRequest, 'get_endpoint', "echo")
    mocker.patch.object(InspectionRequest, 'post_endpoint', "echo")
    mocker.patch('app.harrie5.modules.get.HarrieSession', harrie4_session)
    mocker.patch('app.harrie5.modules.post.HarrieSession', harrie4_session)
    orig_get = config['Inspections']['api_get_request']
    orig_post = config['Inspections']['api_post_response']
    orig_app_mode = config['DEFAULT']['app_mode']
    config['Inspections']['api_get_request'] = 'echo'
    config['Inspections']['api_post_response'] = 'echo'
    config['DEFAULT']['app_mode'] = "ZKVI"
    yield
    config['Inspections']['api_get_request'] = orig_get
    config['Inspections']['api_post_response'] = orig_post
    config['DEFAULT']['app_mode'] = orig_app_mode


def encrypt_smime(data):
    pipe = subprocess.Popen(['echo', json.dumps(data)], stdout=subprocess.PIPE)
    enc_text = subprocess.check_output(
        [
            config['DEFAULT']['openssl_bin'],
            'cms',
            '-stream',
            '-encrypt',
            '-aes-256-cbc',
            '-outform',
            'PEM',
            'ontvanger.pem',
        ],
        stdin=pipe.stdout,
    )
    pipe.wait()
    return str(enc_text, 'utf-8')


def decrypt_audit_trail_request(value):
    box = nacl.public.SealedBox(nacl.public.PrivateKey(rawkey_from_file("audit_db_private_key"), encoder=Base64Encoder))
    return box.decrypt(value, encoder=HexEncoder)


@pytest.fixture
def client_key():
    keyid, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='ec_priv_key_file')
    key = PrivateKey(rawkey, encoder=Base64Encoder)
    return {
        'privkey': key,
        'pubkey': key.public_key,
        'keyid': keyid,
    }


def encrypt_ec(data, key, encoder=Base64Encoder):
    box = SealedBox(key)
    return box.encrypt(data.encode(), encoder=encoder).decode()


def decrypt_ec(data, key):
    box = SealedBox(key)
    return box.decrypt(data.encode(), encoder=HexEncoder).decode()


def random_bytes(amount):
    return bytearray(random.getrandbits(8) for i in range(amount))


@pytest.fixture
def encrypt_key_file():
    current_value = config['DEFAULT']['encrypt_key_file']
    config['DEFAULT']['encrypt_key_file'] = 'test.key'
    with open('test.key', 'w') as test_key:
        test_key.write(base64.b64encode(random_bytes(32)).decode("utf-8"))

    yield
    config['DEFAULT']['encrypt_key_file'] = current_value
    os.remove('test.key')


def encrypt_secretbox(value):
    keyid, key = RetrieveHSMKey().retrieve_rawkey(filename='encrypt_key_file')
    box = nacl.secret.SecretBox(key.encode(), encoder=Base64Encoder)
    nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
    ctext = box.encrypt(value.encode(), nonce, encoder=Base64Encoder)
    nonce = ctext.nonce.decode()
    ctext = ctext.ciphertext.decode()
    return json.dumps({'nonce': nonce, 'ctext': ctext, 'keyid': keyid})


# pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_inspections(mocker, backend_db, wait, harrie4_session, client_key, caplog, encrypt_key_file):
    with backend_db.cursor() as cursor:
        sql = "DELETE FROM public.administrators"
        cursor.execute(sql)

    with backend_db.cursor() as cursor:
        sql = "DELETE FROM public.audit_trails"
        cursor.execute(sql)
    backend_db.commit()

    timestamp = str(datetime.datetime.now())
    caplog.set_level(logging.DEBUG)
    sql = """INSERT INTO administrators
            (name, email, location, street_address, zipcode, city, country, organisation, is_auditor)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
    email = "admin-inspections-user@test.com"
    with backend_db.cursor() as curr:
        curr.execute(sql, ["test", email, "test", "test", "test", "test", "test", None, True])
    backend_db.commit()

    with backend_db.cursor() as curr:
        # Add vaccination to backend_db
        values = {
            "external_id": "d60607d0-e831-42dc-8a5f-342fe83d8399",
            "lot_number": "EJ6795",
            "vaccine_name": "COVID-19 VACCIN PFIZER INJVLST 0,3ML",
            "applicator": "Someone",
            "agb_code": "12345678",
            "selection_criterion": None,
            "year_of_birth": "1970",
            "postal_code_digits": None,
            "first_vaccination": "2021-06-11",
            "second_vaccination": None,
            "gender": None,
            "vaccination_location_postal_code_digits": "0",
            "payload": encrypt_secretbox(
                json.dumps(
                    {
                        "registrant": "test-inspections-registrant@test.com",
                        "version": "test-dev",
                        "surname": "test-surname",
                        "date_of_birth": "1970",
                        "validated": True,
                        "bsn": "000000012",
                        "note": "This is a note about this vaccination",
                    }
                )
            ),
            "orig_message": json.dumps({}),
            "created_at": timestamp,
            "updated_at": None,
            "city": None,
            "region": None,
            "digest": "9c90b140742746f9b610b611b9e58fb9c1bace095675f5c4e9562f7a5b7443a7",
            "type_of_identification": "bsn",
            "validated": True,
            "version": "test-dev",
        }

        sql = "INSERT INTO vaccinations ({}) VALUES ({})".format(
            ", ".join(values.keys()), ", ".join(['%s'] * len(values))  # nosec
        )

        curr.execute(sql, list(values.values()))

    backend_db.commit()

    # Mock harrie-4 inspection request
    test_uuid_vaccination = str(uuid4())
    request = {
        "id": test_uuid_vaccination,
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": "admin-inspections-user@test.com",
        "keyid_client": client_key['keyid'],
        "keyid_server": client_key["keyid"],
        "registration": encrypt_smime(
            {
                "lot_number": encrypt_ec("EJ6795", client_key["pubkey"]),
                "bsn": encrypt_ec("000000012", client_key["pubkey"]),
                "date_of_birth": encrypt_ec("1970", client_key["pubkey"]),
                "version": encrypt_ec("yolo-dev", client_key["pubkey"]),
                "date_of_vaccination": encrypt_ec("2021-05-01", client_key["pubkey"]),
                "location": encrypt_ec("Ergens", client_key["pubkey"]),
                "reason": encrypt_ec("for testing", client_key["pubkey"]),
                "registrant": "admin-inspections-user@test.com",
                "registrant_name": "admin-inspections-user",
                "user_role": "administrator",
                "admin_name": "admin-name",
                "admin_email": "admin-email",
                "organisation": "12345678",
                "datetime": timestamp,
                "validated": True,
            }
        ),
        "response": None,
        "read": False,
        "read_at": None,
        "resolved": False,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    queue_limit = int(config['main']['queuelimit'])

    error_queue = queue.Queue()
    received_queue = queue.Queue(queue_limit)
    smimedecrypted_queue = queue.Queue(queue_limit)
    ecdecrypted_queue = queue.Queue(queue_limit)
    permission_checked_queue = queue.Queue(queue_limit)
    processed_rows_queue = queue.Queue(queue_limit)
    result_queue = queue.Queue(queue_limit)
    audit_log_written_queue = queue.Queue(queue_limit)

    # Row path
    row_error_queue = queue.Queue()
    row_input_queue = queue.Queue(queue_limit)
    row_decrypted_queue = queue.Queue(queue_limit)

    thread = SimpleGet(InspectionRequest, error_queue, received_queue)
    thread.wake()
    wait()
    assert thread.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    thread.stop()

    thread = DecryptSMIME(received_queue, smimedecrypted_queue)
    wait()
    assert thread.is_alive()
    assert not smimedecrypted_queue.empty()
    thread.stop()

    thread = DecryptEC(InspectionRequest, smimedecrypted_queue, ecdecrypted_queue)
    wait()

    assert thread.is_alive()
    assert error_queue.empty()
    assert not ecdecrypted_queue.empty()
    thread.stop()

    thread = CheckPermission(InspectionRequest, error_queue, ecdecrypted_queue, permission_checked_queue)
    wait()

    assert thread.is_alive()
    assert error_queue.empty()
    assert not permission_checked_queue.empty()
    thread.stop()

    thread = DatabaseReaderInput(
        InspectionRequest, error_queue, permission_checked_queue, row_input_queue, processed_rows_queue, row_error_queue
    )  # pylint: disable=line-too-long
    wait()

    assert thread.is_alive()
    assert error_queue.empty()
    assert not processed_rows_queue.empty()
    thread.stop()

    thread = Decrypt(
        InspectionRow, row_error_queue, row_input_queue, row_decrypted_queue
    )  # Decrypt the encrypted fields
    wait()

    assert thread.is_alive()
    assert error_queue.empty()
    assert not row_decrypted_queue.empty()
    thread.stop()

    thread = SetDone(InspectionRow, row_decrypted_queue)  # Signal that processing of the row has been completed
    wait()
    thread.stop()

    thread = Collector(InspectionRequest, error_queue, processed_rows_queue, result_queue)
    wait()
    assert thread.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    thread.stop()

    # Log audit trails for inspection requests:
    thread = DatabaseWriter(InspectionRequest, error_queue, result_queue, audit_log_written_queue)
    wait(2)
    assert thread.is_alive()
    assert error_queue.empty()
    assert not audit_log_written_queue.empty()
    thread.stop()

    result_post_request = json.loads(audit_log_written_queue.get(0).as_json())
    assert result_post_request

    decrypted_payload = json.loads(decrypt_ec(result_post_request["payload"], client_key["privkey"]))
    assert decrypted_payload == {
        "count": 1,
        "result": {
            "d60607d0-e831-42dc-8a5f-342fe83d8399": {
                "agb_code": "12345678",
                "applicator": "Someone",
                "bsn": "000000012",
                "city": None,
                "created_at": datetime.datetime.today().strftime("%Y-%m-%d"),
                "date_of_birth": "1970",
                "first_vaccination": "2021-06-11",
                "second_vaccination": None,
                "gender": None,
                "lot_number": "EJ6795",
                "note": "This is a note about this vaccination",
                "postal_code_digits": None,
                "region": None,
                "registrant": "test-inspections-registrant@test.com",
                "selection_criterion": None,
                "surname": "test-surname",
                "type_of_identification": "bsn",
                "updated_at": None,
                "vaccination_location_postal_code_digits": 0,
                "vaccine_name": "COVID-19 VACCIN PFIZER INJVLST 0,3ML",
                "validated": True,
                "version": "test-dev",
                "year_of_birth": 1970,
            }
        },
    }

    # Post the results back to harrie 4:
    thread = Post(InspectionRequest, error_queue, audit_log_written_queue)
    wait()
    assert thread.is_alive()
    assert error_queue.empty()
    assert audit_log_written_queue.empty()
    thread.stop()

    # Test if the audit trail has been written successfully (also decrypt the audit trail to test the values)
    with backend_db.cursor() as cursor:
        sql = "SELECT id, user_email, request, created_at, bsn_external, event_code, action_code, allowed_admin_view, failed FROM public.audit_trails"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert results
        assert len(results) == 1

        result = results[0]
        audit_id = result[0]
        audit_user_email = result[1]
        audit_request = result[2]
        audit_created_at = result[3]
        audit_bsn_external = result[4]
        audit_event_code = result[5]
        audit_action_code = result[6]
        audit_allowed_admin_view = result[7]
        audit_failed = result[8]

        assert audit_id
        assert audit_user_email == "admin-inspections-user@test.com"
        assert audit_request
        oid = config['main']['oid']
        assert json.loads(decrypt_audit_trail_request(audit_request)) == {
            "relation": "dokterassistent",
            "user": "admin-inspections-user@test.com",
            "activity_code": "{},Harrie-5,030001,'Inzage eerdere vaccinatie'".format(oid),
            "user_role": "05",
            "source": f"gebruikersinvoer+{config['DEFAULT']['app_env']}/{config['DEFAULT']['app_name']}",
            "authorization": "uzi-pas/client-cert",
            "consent_profile": "Geen bijzonderheden",
            "access_control": "TTTF",
            "data": {
                "bsn": "000000012",
                "date_of_birth": "1970",
                "user_email": "admin-inspections-user@test.com",
                "user_name": "admin-inspections-user",
                "user_role_text": "administrator",
                "organisation": "12345678",
                "admin_email": "admin-email",
                "admin_name": "admin-name",
                "reason": "for testing",
                "activity": "Inzage eerdere vaccinatie",
            },
        }
        assert audit_created_at
        assert audit_bsn_external
        assert audit_bsn_external == compute_identity_hash("000000012", "1970", "test-surname")
        assert audit_event_code == "030001"
        assert audit_action_code == "READ"

        # These inspections are done by the health professional
        # Which should make these actions visible when retrieving the audit trails
        assert audit_allowed_admin_view
        assert not audit_failed
