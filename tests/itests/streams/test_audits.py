import json #pylint: disable=too-many-lines
import subprocess
import random
import logging
from datetime import datetime, date, timedelta
from uuid import uuid4
from queue import Queue

import pytest
import psycopg2.extras
from nacl.public import PrivateKey, SealedBox
from nacl.encoding import Base64Encoder, HexEncoder

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.config import config
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.post import Post
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.collector import Collector
from app.harrie5.modules.state import SetDone
from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.models.auditrequest import AuditRequest
from app.harrie5.models.auditrow import AuditRow
from app.harrie5.utils.format import compute_identity_hash

@pytest.fixture(scope='module')
def bsn():
    return ''.join(random.choice("0123456789") for x in range(9))

@pytest.fixture(scope='module')
def bsn_external(bsn): #pylint: disable=redefined-outer-name
    date_of_birth = "a-random-date"
    surname = "Testerson"
    id_hash = compute_identity_hash(bsn, date_of_birth, surname)
    return {
        'bsn': bsn,
        'dob': date_of_birth,
        'surname': surname,
        'id_hash': id_hash,
        'other_hash': "z" + id_hash
    }


@pytest.fixture
def client_key():
    keyid, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='ec_priv_key_file')
    key = PrivateKey(rawkey, encoder=Base64Encoder)
    return {
        'privkey': key,
        'pubkey': key.public_key,
        'keyid': keyid,
    }

@pytest.fixture(autouse=True)
def setup_config(mocker, harrie4_session):
    mocker.patch.object(AuditRequest, 'get_endpoint', "echo")
    mocker.patch.object(AuditRequest, 'post_endpoint', "echo")
    mocker.patch('app.harrie5.modules.get.HarrieSession', harrie4_session)
    mocker.patch('app.harrie5.modules.post.HarrieSession', harrie4_session)
    orig_get = config['Audits']['api_get_request']
    orig_post = config['Audits']['api_post_response']
    config['Audits']['api_get_request'] = 'echo'
    config['Audits']['api_post_response'] = 'echo'
    yield
    config['Audits']['api_get_request'] = orig_get
    config['Audits']['api_post_response'] = orig_post

@pytest.fixture(scope='module')
def ec_keys():
    keyid, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='audit_db_private_key')
    privkey = PrivateKey(rawkey, encoder=Base64Encoder)
    return {
        'privkey': privkey,
        'pubkey': privkey.public_key,
        'keyid': keyid,
    }

@pytest.fixture(autouse=True, scope='module')
def setup_users(backend_db):
    sql = """INSERT INTO organisations
            (label, agb_code) 
            VALUES (%s, %s) RETURNING id;"""
    with backend_db.cursor() as curr:
        curr.execute(sql, ["test", "test"])
        org_id = curr.fetchone()[0]
    sql = """INSERT INTO administrators
            (name, email, location, street_address, zipcode, city, country, organisation)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id;"""
    email = "admin@test.com"
    with backend_db.cursor() as curr:
        curr.execute(sql, ["test", email, "test", "test", "test", "test", "test", org_id])
        admin_id = curr.fetchone()[0]
    sql = """INSERT INTO registrants
            (id, external_id, email, is_admin, created_by, active, permission_inspections)
            VALUES (%s, %s, %s, %s, %s, %s, %s)"""
    user1 = "test@test.com"
    user2 = "other@test.com"
    user3 = "noadmin@test.com"
    with backend_db.cursor() as curr:
        curr.execute(sql, [admin_id, admin_id, email, True, admin_id, True, True])
        curr.execute(sql, [admin_id+1, admin_id+1, user1, False, admin_id, True, False])
        curr.execute(sql, [admin_id+2, admin_id+2, user2, False, admin_id, True, False])
        curr.execute(sql, [admin_id+3, admin_id+3, user3, False, None, True, False])
    backend_db.commit()
    return {
        "org_id": org_id,
        "admin_id": admin_id,
        "admin_email": email,
        "user1": user1,
        "user2": user2,
        "user3": user3
    }

@pytest.fixture(autouse=True, scope='module')
def expected_body(backend_db, ec_keys, bsn_external): #pylint: disable=redefined-outer-name
    sql = "DELETE FROM audit_trails;"
    with backend_db.cursor() as curr:
        curr.execute(sql)
    backend_db.commit()
    sql = """INSERT INTO audit_trails
            (user_email, request, bsn_external, event_code, action_code, allowed_admin_view)
            VALUES (%s, %s, %s, %s, %s, %s)"""
    user_email = "test@test.com"
    id_hash = bsn_external['id_hash']
    other_hash = bsn_external['other_hash']
    event_code = "010001"
    action_code = "READ"
    allowed_admin_view = True
    orig_request = {
        "relation": "test",
        "user": "test",
        "activity_code": "{},Harrie-5,{},'{}'".format("test", "test", "test"),
        "user_role": "05",
        "source": "test/harrie-5",
        "authorization": "test",
        "consent_profile": "Geen bijzonderheden",
        "access_control": "TTTF",
        "data": {
            "additional": "data",
            "test": "test"
        }
    }
    request = encrypt_ec(json.dumps(orig_request), ec_keys['pubkey'], HexEncoder)
    with backend_db.cursor() as curr:
        curr.execute(sql, [user_email, request, id_hash, event_code,
            action_code, allowed_admin_view])
        curr.execute(sql, [user_email, request, id_hash, event_code,
            action_code, allowed_admin_view])
        curr.execute(sql, [user_email, request, other_hash, event_code,
            action_code, allowed_admin_view])
        curr.execute(sql, ["noadmin@test.com", request, other_hash, event_code,
            action_code, allowed_admin_view])
    backend_db.commit()
    expected = {
        "user_email": user_email,
        "bsn_external": id_hash,
        "event_code": event_code,
        "action_code": action_code,
        "request": orig_request,
        "created_at": date.today().isoformat(),
        "failed": False
    }
    return expected

def read_audit_trails(backend_db, email):
    sql = "SELECT * FROM audit_trails WHERE user_email = %s ORDER BY created_at DESC;"
    with backend_db.cursor(cursor_factory = psycopg2.extras.DictCursor) as curr:
        curr.execute(sql, [email])
        return curr.fetchall()

def encrypt_smime(data):
    pipe = subprocess.Popen(['echo', json.dumps(data)], stdout=subprocess.PIPE)
    enc_text = subprocess.check_output(['openssl', 'cms', '-stream', '-encrypt', '-aes-256-cbc',
        '-outform', 'PEM', 'ontvanger.pem'], stdin=pipe.stdout)
    pipe.wait()
    return str(enc_text, 'utf-8')

def encrypt_ec(data, key, encoder=Base64Encoder):
    box = SealedBox(key)
    return box.encrypt(data.encode(), encoder=encoder).decode()

def decrypt_ec(data, key):
    box = SealedBox(key)
    return box.decrypt(data.encode(), encoder=HexEncoder).decode()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_nivo_1(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id']
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, user_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "010001": {
            "READ": {
                "count": 2,
                "failed_count": 0
            }
        }
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 2
    check_body = body["result"][-1]
    uid = check_body.pop("id") # Check seperately because who knows what this is
    assert uid
    assert check_body == expected_body
    assert body["aggregate"] == expected_aggr
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, user_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == user_email
    assert trail["bsn_external"] == bsn_external['id_hash']
    assert trail["event_code"] == "020001"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is False
    assert trail['failed'] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "01"
    assert request["relation"] == "Geen"
    assert request["user"] == user_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TFTF"
    assert len(request["data"]["found_ids"]) == 2

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_nivo_2(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "registrant": encrypt_ec("test@test.com", client_key['pubkey']),
        "organisation": setup_users['org_id'],
        "role": encrypt_ec("05", client_key['pubkey']),
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = "test@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, user_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "010001": {
            "READ": {
                "count": 3,
                "failed_count": 0
            }
        }
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 3
    check_body = body["result"][-1]
    uid = check_body.pop("id")
    assert uid
    assert check_body == expected_body
    assert body["aggregate"] == expected_aggr
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, user_email)
    assert len(trails) == pre + 2

    trail = trails[0]
    assert trail["user_email"] == user_email
    assert trail["bsn_external"] == bsn_external['id_hash']
    assert trail["event_code"] == "020002"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail['failed'] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "05"
    assert request["relation"] == "Geen"
    assert request["user"] == user_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"
    assert len(request["data"]["found_ids"]) == 2

    trail = trails[1]
    assert trail["user_email"] == user_email
    assert trail["bsn_external"] == bsn_external['other_hash']
    assert trail["event_code"] == "020002"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail['failed'] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "05"
    assert request["relation"] == "Geen"
    assert request["user"] == user_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"
    assert len(request["data"]["found_ids"]) == 1

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_nivo_3(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "registrant": encrypt_ec("test@test.com", client_key['pubkey']),
        "organisation": setup_users['org_id'],
        "role": encrypt_ec("06", client_key['pubkey']),
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait(2)
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "010001": {
            "READ": {
                "count": 3,
                "failed_count": 0
            }
        },
        "020002": {
            "READ": {
                "count": 2,
                "failed_count": 0
            }
        },
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 5
    check_body = body["result"][-1]
    uid = check_body.pop("id")
    assert uid
    assert check_body == expected_body
    assert body["aggregate"] == expected_aggr
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre + 2

    trail = trails[0]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] == bsn_external['other_hash']
    assert trail["event_code"] == "020003"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail['failed'] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "06"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"
    assert len(request["data"]["found_ids"]) == 2

    trail = trails[1]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] == bsn_external['id_hash']
    assert trail["event_code"] == "020003"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail['failed'] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "06"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"
    assert len(request["data"]["found_ids"]) == 3

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()

def test_organisation_flow(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "organisation": setup_users["org_id"],
        "role": encrypt_ec("06", client_key['pubkey']),
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait(2)
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "admin@test.com": {
            "020003": {
                "READ": {
                    "count": 2,
                    "failed_count": 0
                }
            },
        },
        "test@test.com": {
            "010001": {
                "READ": {
                    "count": 3,
                    "failed_count": 0
                }
            },
            "020002": {
                "READ": {
                    "count": 2,
                    "failed_count": 0
                }
            },
        }
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 7
    assert not body["result"]
    assert body["aggregate"] == expected_aggr
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] is None
    assert trail["event_code"] == "020013"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail["failed"] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "06"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()

def test_aggregate_flow(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "registrant": encrypt_ec("test@test.com", client_key['pubkey']),
        "organisation": setup_users['org_id'],
        "role": encrypt_ec("05", client_key['pubkey']),
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = "test@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "is_aggregate": True
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, user_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait(2)
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        user_email: {
            "010001": {
                "READ": {
                    "count": 3,
                    "failed_count": 0
                }
            },
            "020002": {
                "READ": {
                    "count": 2,
                    "failed_count": 0
                }
            },
        }
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 5
    assert not body["result"]
    assert body["aggregate"] == expected_aggr
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, user_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == user_email
    assert trail["bsn_external"] is None
    assert trail["event_code"] == "020012"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail['failed'] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "05"
    assert request["relation"] == "Geen"
    assert request["user"] == user_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_date_start(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, setup_users):
    curr_date = date.today()
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "start_date": curr_date.isoformat(),
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "010001": {
            "READ": {
                "count": 2,
                "failed_count": 0
            }
        },
        '020001': {'READ': {'count': 1, 'failed_count': 0}},
        '020002': {'READ': {'count': 1, 'failed_count': 0}},
        '020003': {'READ': {'count': 1, 'failed_count': 0}}
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 5
    check_body = body["result"][-1]
    uid = check_body.pop("id")
    assert uid
    assert check_body == expected_body
    assert body["aggregate"] == expected_aggr

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_date_end(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, setup_users):
    curr_date = date.today()
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "end_date": (curr_date + timedelta(days=1)).isoformat(),
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "010001": {
            "READ": {
                "count": 2,
                "failed_count": 0
            }
        },
        '020001': {'READ': {'count': 1, 'failed_count': 0}},
        '020002': {'READ': {'count': 1, 'failed_count': 0}},
        '020003': {'READ': {'count': 1, 'failed_count': 0}}
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 5
    check_body = body["result"][-1]
    uid = check_body.pop("id")
    assert uid
    assert check_body == expected_body
    assert body["aggregate"] == expected_aggr

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_date_start_and_end(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, setup_users):
    curr_date = date.today()
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "start_date": curr_date.isoformat(),
        "end_date": (curr_date + timedelta(days=1)).isoformat()
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    expected_aggr = {
        "010001": {
            "READ": {
                "count": 2,
                "failed_count": 0
            }
        },
        '020001': {'READ': {'count': 1, 'failed_count': 0}},
        '020002': {'READ': {'count': 1, 'failed_count': 0}},
        '020003': {'READ': {'count': 1, 'failed_count': 0}}
    }

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 5
    check_body = body["result"][-1]
    uid = check_body.pop("id")
    assert uid
    assert check_body == expected_body
    assert body["aggregate"] == expected_aggr

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_date_start_bad(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, bsn_external, setup_users):
    curr_date = date.today()
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "start_date": (curr_date + timedelta(days=1)).isoformat(),
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 0

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_date_end_bad(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, bsn_external, setup_users):
    curr_date = date.today()
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "end_date": (curr_date - timedelta(days=1)).isoformat(),
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 0

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_pagination(mocker, harrie4_session, backend_db, ec_keys, wait, expected_body, client_key, bsn_external, setup_users):
    orig_limit = config['Audits']['pagination_limit']
    config['Audits']['pagination_limit'] = "1"

    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    threads = []

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    threads.append(t)

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    threads.append(t)

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    threads.append(t)

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert not row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    threads.append(t)

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    threads.append(t)

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert len(body["result"]) == 1
    check_body = body["result"][0]
    uid = check_body.pop("id")
    assert uid

    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id'],
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    user_email = setup_users['user1']
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": user_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None,
        "request_offset": uid
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    t.stop()
    t.wake()

    wait()

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert len(body["result"]) == 1
    check_body = body["result"][0]
    prev_id = uid
    uid = check_body.pop("id")
    assert uid
    assert uid != prev_id

    config['Audits']['pagination_limit'] = orig_limit

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_no_logs_person(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    bsn = "000000000"
    surname = "fake"
    dob = "1970-01-01"
    id_hash = compute_identity_hash(bsn, dob, surname)
    orig_registration = {
        "bsn": encrypt_ec(bsn, client_key['pubkey']),
        "surname": encrypt_ec(surname, client_key['pubkey']),
        "date_of_birth": encrypt_ec(dob, client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": setup_users['org_id']
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 0
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] == id_hash
    assert trail["event_code"] == "020001"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is False
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "01"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TFTF"
    assert len(request["data"]["found_ids"]) == 0

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_no_logs_registrant(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "registrant": encrypt_ec("other@test.com", client_key['pubkey']),
        "organisation": setup_users['org_id'],
        "role": encrypt_ec("06", client_key['pubkey'])
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    response_queue = Queue()
    result_queue = Queue()
    post_queue = Queue()

    row_error_queue = Queue()
    row_input_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert not checked_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseReaderInput(AuditRequest, error_queue, checked_queue, row_input_queue, response_queue, row_error_queue)
    wait()
    assert t.is_alive()
    assert row_input_queue.empty()
    assert not response_queue.empty()
    assert error_queue.empty()
    assert row_error_queue.empty()
    t.stop()

    t = Collector(AuditRequest, error_queue, response_queue, result_queue)
    wait()
    assert t.is_alive()
    assert not result_queue.empty()
    assert error_queue.empty()
    t.stop()

    obj = result_queue.get(timeout=1)
    enc_body = json.loads(obj.as_json())['payload']
    body = json.loads(decrypt_ec(enc_body, client_key['privkey']))
    assert body["count"] == 0
    result_queue.put(obj)

    t = DatabaseWriter(AuditRequest, error_queue, result_queue, post_queue)
    wait()
    assert t.is_alive()
    assert not post_queue.empty()
    assert row_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] is None
    assert trail["event_code"] == "020003"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "06"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"
    assert len(request["data"]["found_ids"]) == 0

    t = Post(AuditRequest, error_queue, post_queue)
    wait()
    assert error_queue.empty()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

    t = SetDone(AuditRow, row_input_queue)
    assert t.is_alive()
    assert row_error_queue.empty()
    t.stop()


#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_wrong_organisation(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, bsn_external, caplog):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "bsn": encrypt_ec(bsn_external['bsn'], client_key['pubkey']),
        "surname": encrypt_ec(bsn_external['surname'], client_key['pubkey']),
        "date_of_birth": encrypt_ec(bsn_external['dob'], client_key['pubkey']),
        "role": encrypt_ec("01", client_key['pubkey']),
        "organisation": "other"
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    processed_error_queue = Queue()
    fallback_error_queue = Queue()
    notify_error_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert checked_queue.empty()
    assert not error_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, processed_error_queue)
    wait()
    assert t.is_alive()
    assert not processed_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseWriter(AuditRequest, fallback_error_queue, processed_error_queue, notify_error_queue)
    wait()
    assert t.is_alive()
    assert fallback_error_queue.empty()
    assert not notify_error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] == bsn_external['id_hash']
    assert trail["event_code"] == "020001"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is False
    assert trail['failed'] is True
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "01"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TFTF"
    assert len(request["data"]["found_ids"]) == 0

    resp = notify_error_queue.get(timeout=1)
    resp_json = resp.as_json()
    resp_data = json.loads(resp_json)

    assert resp_data['is_failed'] is True
    notify_error_queue.put(resp)

    t = Post(AuditRequest, None, notify_error_queue)
    wait()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()


#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_wrong_admin(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, bsn_external, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "registrant": encrypt_ec("noadmin@test.com", client_key['pubkey']),
        "role": encrypt_ec("06", client_key['pubkey']),
        "organisation": setup_users['org_id']
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    processed_error_queue = Queue()
    fallback_error_queue = Queue()
    notify_error_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert checked_queue.empty()
    assert not error_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, processed_error_queue)
    wait()
    assert t.is_alive()
    assert not processed_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseWriter(AuditRequest, fallback_error_queue, processed_error_queue, notify_error_queue)
    wait()
    assert t.is_alive()
    assert fallback_error_queue.empty()
    assert not notify_error_queue.empty()
    t.stop()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre + 1

    trail = trails[0]
    assert trail["user_email"] == admin_email
    assert trail["bsn_external"] is None
    assert trail["event_code"] == "020003"
    assert trail["action_code"] == "READ"
    assert trail["allowed_admin_view"] is True
    assert trail['failed'] is True
    request = json.loads(decrypt_ec(trail["request"], ec_keys['privkey']))
    assert request["user_role"] == "06"
    assert request["relation"] == "Geen"
    assert request["user"] == admin_email
    assert request["source"] == "prod/harrie-5"
    assert request["access_control"] == "TTTF"
    assert len(request["data"]["found_ids"]) == 0

    resp = notify_error_queue.get(timeout=1)
    resp_json = resp.as_json()
    resp_data = json.loads(resp_json)

    assert resp_data['is_failed'] is True
    notify_error_queue.put(resp)

    t = Post(AuditRequest, None, notify_error_queue)
    wait()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, unused-argument
def test_unimplemented_flow(mocker, harrie4_session, backend_db, ec_keys, wait, client_key, bsn_external, caplog, setup_users):
    caplog.set_level(logging.DEBUG)
    orig_registration = {
        "oh": "no"
    }
    registration = encrypt_smime(orig_registration)
    timestamp = str(datetime.now())
    admin_email = "admin@test.com"
    request = {
        "id": str(uuid4()),
        "created_at": timestamp,
        "updated_at": timestamp,
        "requester": admin_email,
        "public_key": Base64Encoder.encode(bytes(client_key['pubkey'])).decode(),
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": ec_keys["keyid"],
        "response": None
    }
    mocker.patch.object(harrie4_session, 'get', lambda self, x: self.request("GET", x, json=request))

    error_queue = Queue()
    received_queue = Queue()
    smime_decrypted_queue = Queue()
    ec_decrypted_queue = Queue()
    checked_queue = Queue()
    processed_error_queue = Queue()
    fallback_error_queue = Queue()
    notify_error_queue = Queue()

    pre = len(read_audit_trails(backend_db, admin_email))

    t = SimpleGet(AuditRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()
    t.wake()

    t = DecryptSMIME(received_queue, smime_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not smime_decrypted_queue.empty()
    t.stop()

    t = DecryptEC(AuditRequest, smime_decrypted_queue, ec_decrypted_queue)
    wait()
    assert t.is_alive()
    assert not ec_decrypted_queue.empty()
    t.stop()

    t = CheckPermission(AuditRequest, error_queue, ec_decrypted_queue, checked_queue)
    wait()
    assert t.is_alive()
    assert checked_queue.empty()
    assert not error_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, processed_error_queue)
    wait()
    assert t.is_alive()
    assert not processed_error_queue.empty()
    assert error_queue.empty()
    t.stop()

    t = DatabaseWriter(AuditRequest, fallback_error_queue, processed_error_queue, notify_error_queue)
    wait()
    assert t.is_alive()
    assert not fallback_error_queue.empty()
    assert notify_error_queue.empty()
    t.stop()

    t = ErrorHandler(fallback_error_queue, notify_error_queue)
    wait()
    assert t.is_alive()
    assert fallback_error_queue.empty()
    assert not notify_error_queue.empty()

    trails = read_audit_trails(backend_db, admin_email)
    assert len(trails) == pre

    resp = notify_error_queue.get(timeout=1)
    resp_json = resp.as_json()
    resp_data = json.loads(resp_json)

    assert resp_data['is_failed'] is True
    notify_error_queue.put(resp)

    t = Post(AuditRequest, None, notify_error_queue)
    wait()
    assert t.is_alive()
    assert "Posted" in caplog.text
    t.stop()
