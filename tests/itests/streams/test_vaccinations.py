import json
import random
import subprocess
import queue
import logging
import copy

from datetime import datetime, timedelta
from uuid import uuid4

import unittest
import pytest
import psycopg2
from nacl.public import PrivateKey, SealedBox
from nacl.encoding import Base64Encoder

from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.config import config
from app.harrie5.modules.get import Get
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.modules.enrich import Enrich
from app.harrie5.modules.validate import Validate
from app.harrie5.modules.encrypt import Encrypt
from app.harrie5.modules.write import WriteVaccinations
from app.harrie5.modules.write import WriteMetrics
from app.harrie5.modules.notify import Notify

@pytest.fixture
def bsn():
    return ''.join(random.choice("0123456789") for x in range(9))

@pytest.fixture(autouse=True, scope='module')
def setup_config(module_mocker, harrie4_session):
    module_mocker.patch('app.harrie5.modules.get.HarrieSession', harrie4_session)
    module_mocker.patch('app.harrie5.modules.notify.HarrieSession', harrie4_session)
    orig_get = config['Vaccination']['api_get_random']
    orig_count = config['Vaccination']['api_get_count']
    orig_sync = config['Vaccination']['api_post_sync']
    orig_notify = config['Vaccination']['api_post_notification']
    orig_validators = config['Vaccination']['validate_plugins']
    config['Vaccination']['api_get_random'] = 'echo'
    config['Vaccination']['api_post_sync'] = '/echo?key=success&value=true'
    config['Vaccination']['api_post_notification'] = 'echo'
    config['Vaccination']['api_get_count'] = '/response_code/200'
    config['Vaccination']['validate_plugins'] = ""
    yield
    config['Vaccination']['api_get_random'] = orig_get
    config['Vaccination']['api_post_response'] = orig_sync
    config['Vaccination']['api_post_notification'] = orig_notify
    config['Vaccination']['api_get_count'] = orig_count
    config['Vaccination']['validate_plugins'] = orig_validators

@pytest.fixture(autouse=True, scope='module')
def admin(backend_db):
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
    with backend_db.cursor() as curr:
        curr.execute(sql, [admin_id, admin_id, email, True, admin_id, True, True])
    backend_db.commit()
    yield {
        "email": email,
        "org": org_id
    }
    with backend_db.cursor() as curr:
        curr.execute("DELETE FROM administrators; DELETE FROM registrants; DELETE FROM organisations;")
    backend_db.commit()

@pytest.fixture
#pylint: disable=redefined-outer-name
def vaccination_requests(bsn, admin, backend_db):
    base_data = {
        "agb_code": "12345678",
        "applicator": "Testerson",
        "applicator_function": "Arts",
        "bsn": bsn,
        "date_of_birth": "1970",
        "date_of_vaccination": "2021-06-09",
        "filename": "",
        "firstname": "Jan",
        "island_code": "",
        "location": "Teststad",
        "lot_number": "EJ6795",
        "note": "A note",
        "prefix_surname": "de",
        "row_number": "",
        "sedula": "",
        "selection_criterion": "",
        "source": "test",
        "street_name": "Teststraat",
        "surname": "Jansen",
        "type": "bsn",
        "vaccination_number": "1",
        "vaccine_name": "COVID-19 VACCIN PFIZER INJVLST 0,3ML",
        "zorgnummer": "",
        "registrant": admin['email'],
        "user_role": "05",
        "organisation": admin['org'],
        "admin_email": admin['email'],
        "admin_name": "admin",
        "registrant_name": "admin",
        "vaccination_booster": "",
        "vaccination_number_3_booster": ""
    }

    no_opt_in = copy.deepcopy(base_data)
    no_opt_in['type'] = "no-opt-in"
    no_opt_in['bsn'] = ""

    bescas = copy.deepcopy(base_data)
    bescas['type'] = 'bescas'
    bescas['location'] = "BO"

    sedula = copy.deepcopy(base_data)
    sedula['bsn'] = ""
    sedula['island_code'] = "3001"
    sedula["sedula"] = "123456789"
    sedula["type"] = "sedula"
    sedula["zorgnummer"] = "1234"

    third_vaccination = copy.deepcopy(base_data)
    third_vaccination["vaccination_number"] = "3"

    requests = [base_data, no_opt_in, bescas, sedula, third_vaccination]

    for i, request in enumerate(requests):
        now = datetime.now()
        mod_now = now + timedelta(seconds=i)
        request['datetime'] = mod_now.strftime("%Y-%m-%dT%H:%M:%S+01:00")

    yield requests

    with backend_db.cursor() as curr:
        curr.execute("DELETE FROM vaccinations; DELETE FROM audit_trails; DELETE FROM dossiers;")
    backend_db.commit()

@pytest.fixture
def client_key():
    keyid, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='ec_priv_key_file')
    key = PrivateKey(rawkey, encoder=Base64Encoder)
    return {
        'privkey': key,
        'pubkey': key.public_key,
        'keyid': keyid,
    }

#pylint: disable=redefined-outer-name
def encrypt_vaccination(vaccination_request, client_key):
    enc_fields = Vaccination.get_fields('decrypt_fields')
    for field in enc_fields:
        value = vaccination_request[field]
        vaccination_request[field] = encrypt_ec(value, client_key['pubkey'])
    return vaccination_request

def encrypt_smime(data):
    pipe = subprocess.Popen(['echo', json.dumps(data)], stdout=subprocess.PIPE)
    enc_text = subprocess.check_output([config['DEFAULT']['openssl_bin'], 'cms', '-stream', '-encrypt', '-aes-256-cbc',
        '-outform', 'PEM', 'ontvanger.pem'], stdin=pipe.stdout)
    pipe.wait()
    return str(enc_text, 'utf-8')

def encrypt_ec(data, key, encoder=Base64Encoder):
    box = SealedBox(key)
    return box.encrypt(data.encode(), encoder=encoder).decode()

def decrypt_ec(data, key, encoder=Base64Encoder):
    box = SealedBox(key)
    return box.decrypt(data.encode(), encoder=encoder).decode()

def read_audit_trails(backend_db, email):
    sql = "SELECT * FROM audit_trails WHERE user_email = %s ORDER BY created_at DESC;"
    with backend_db.cursor(cursor_factory = psycopg2.extras.DictCursor) as curr:
        curr.execute(sql, [email])
        return curr.fetchall()

def read_vaccinations(backend_db):
    return read_sql(backend_db, "vaccinations")

def read_dossiers(backend_db):
    return read_sql(backend_db, "dossiers")

def read_metrics(backend_db):
    return read_sql(backend_db, "processing_metrics")

def read_failed(backend_db):
    return read_sql(backend_db, "failed_registrations")

def read_sql(backend_db, table):
    sql = "SELECT * FROM {}".format(table)
    with backend_db.cursor(cursor_factory = psycopg2.extras.DictCursor) as curr:
        curr.execute(sql)
        return curr.fetchall()

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, cell-var-from-loop
def test_brba_vaccination(vaccination_requests, backend_db, admin, harrie4_session, wait, client_key, caplog, subtests):
    caplog.set_level(logging.DEBUG)
    orig_mode = config['DEFAULT']['app_name']
    config['DEFAULT']['app_name'] = "BRBA"
    for vaccination_request in vaccination_requests:
        with subtests.test(type=vaccination_request['type']):
            enc_vacc = encrypt_vaccination(vaccination_request, client_key)
            registration = encrypt_smime(enc_vacc)
            request = {
                "id": str(uuid4()),
                "synchronized_at": None,
                "synchronized": False,
                "registration": registration,
                "keyid_client": client_key['keyid'],
                "keyid_server": client_key['keyid']
            }
            harrie4_session.json = request

            wait(4)

            error_queue = queue.Queue()
            received_queue = queue.Queue()
            smimedecrypted_queue = queue.Queue()
            ecdecrypted_queue = queue.Queue()
            enriched_queue = queue.Queue()
            validated_queue = queue.Queue()
            encrypted_queue = queue.Queue()
            written_queue = queue.Queue()
            metrics_queue = queue.Queue()
            notifyerror_queue = queue.Queue()

            pre = len(read_vaccinations(backend_db))
            pre_audits = len(read_audit_trails(backend_db, admin['email']))
            pre_metrics = len(read_metrics(backend_db))

            t = Get(Vaccination, error_queue, received_queue)
            t.wake()
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not received_queue.empty()
            t.stop()

            t = DecryptSMIME(received_queue, smimedecrypted_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not smimedecrypted_queue.empty()
            t.stop()

            t = DecryptEC(Vaccination, smimedecrypted_queue, ecdecrypted_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not ecdecrypted_queue.empty()
            t.stop()

            t = Validate(Vaccination, ecdecrypted_queue, validated_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not validated_queue.empty()
            t.stop()

            t = Enrich(Vaccination, validated_queue, enriched_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not enriched_queue.empty()
            t.stop()

            t = Encrypt(Vaccination, enriched_queue, encrypted_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not encrypted_queue.empty()
            t.stop()

            t = WriteVaccinations(Vaccination, encrypted_queue, written_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not written_queue.empty()
            t.stop()

            t = WriteMetrics(Vaccination, written_queue, metrics_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not metrics_queue.empty()
            t.stop()

            message = metrics_queue.get(timeout=1)
            metric_count = len(message.metrics)
            metrics_queue.put(message)

            t = Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue])
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            t.stop()

            assert not message.get_busy()
            assert not message.get_failed()

            post = len(read_vaccinations(backend_db))
            post_audits = len(read_audit_trails(backend_db, admin['email']))
            post_metrics = len(read_metrics(backend_db))

            assert post == pre+1
            assert post_audits == pre_audits
            assert post_metrics == pre_metrics+metric_count

    config['DEFAULT']['app_name'] = orig_mode

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name, cell-var-from-loop
def test_zkvi_vaccination(vaccination_requests, backend_db, admin, harrie4_session, wait, client_key, caplog, subtests):
    caplog.set_level(logging.DEBUG)
    orig_mode = config['DEFAULT']['app_name']
    config['DEFAULT']['app_name'] = "ZKVI"
    for vaccination_request in vaccination_requests:
        with subtests.test(type=vaccination_request['type']):
            enc_vacc = encrypt_vaccination(vaccination_request, client_key)
            registration = encrypt_smime(enc_vacc)
            request = {
                "id": str(uuid4()),
                "synchronized_at": None,
                "synchronized": False,
                "registration": registration,
                "keyid_client": client_key['keyid'],
                "keyid_server": client_key['keyid']
            }
            harrie4_session.json = request

            wait(4)

            error_queue = queue.Queue()
            received_queue = queue.Queue()
            smimedecrypted_queue = queue.Queue()
            ecdecrypted_queue = queue.Queue()
            enriched_queue = queue.Queue()
            validated_queue = queue.Queue()
            encrypted_queue = queue.Queue()
            written_queue = queue.Queue()
            metrics_queue = queue.Queue()
            notifyerror_queue = queue.Queue()

            pre = len(read_vaccinations(backend_db))
            pre_audits = len(read_audit_trails(backend_db, admin['email']))
            pre_metrics = len(read_metrics(backend_db))

            t = Get(Vaccination, error_queue, received_queue)
            t.wake()
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not received_queue.empty()
            t.stop()

            t = DecryptSMIME(received_queue, smimedecrypted_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not smimedecrypted_queue.empty()
            t.stop()

            t = DecryptEC(Vaccination, smimedecrypted_queue, ecdecrypted_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not ecdecrypted_queue.empty()
            t.stop()

            t = Validate(Vaccination, ecdecrypted_queue, validated_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not validated_queue.empty()
            t.stop()

            t = Enrich(Vaccination, validated_queue, enriched_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not enriched_queue.empty()
            t.stop()

            t = Encrypt(Vaccination, enriched_queue, encrypted_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not encrypted_queue.empty()
            t.stop()

            t = WriteVaccinations(Vaccination, encrypted_queue, written_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not written_queue.empty()
            t.stop()

            t = WriteMetrics(Vaccination, written_queue, metrics_queue)
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            assert not metrics_queue.empty()
            t.stop()

            message = metrics_queue.get(timeout=1)
            metric_count = len(message.metrics)
            metrics_queue.put(message)

            t = Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue])
            wait()
            assert t.is_alive()
            assert error_queue.empty()
            t.stop()

            assert not message.get_busy()
            assert not message.get_failed()

            post = len(read_vaccinations(backend_db))
            post_audits = len(read_audit_trails(backend_db, admin['email']))
            post_metrics = len(read_metrics(backend_db))

            assert post == pre+1
            assert post_audits == pre_audits+1
            assert post_metrics == pre_metrics+metric_count

    config['DEFAULT']['app_name'] = orig_mode

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_zkvi_dossier_vaccination(mocker, vaccination_requests, backend_db, admin, harrie4_session, wait, client_key, caplog, bsn):
    caplog.set_level(logging.DEBUG)
    orig_mode = config['DEFAULT']['app_name']
    config['DEFAULT']['app_name'] = "ZKVI"
    vaccination_request = vaccination_requests[0]
    vaccination_request['type'] = "dossier_vaccination"
    vaccination_request['first_vaccination'] = vaccination_request['datetime']
    vaccination_request['second_vaccination'] = ""
    enc_vacc = encrypt_vaccination(vaccination_request, client_key)
    registration = encrypt_smime(enc_vacc)
    request = {
        "id": str(uuid4()),
        "synchronized_at": None,
        "synchronized": False,
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": client_key['keyid']
    }
    dossier = {
        "bsn": bsn,
        "first_name": "Jan",
        "prefix_surname": "",
        "surname": "Jansen",
        "date_of_birth": "1970",
        "date_of_vaccination": datetime.now().isoformat(),
        "lot_number": "EJ6795",
        "location": "Teststad",
        "health_declaration_notes": "note",
        "vaccine_name": "COVID-19 VACCIN PFIZER INJVLST 0,3ML",
        "vaccination_number": "1",
        "agb_code": "12345678",
        "health_declaration": "",
        "applicator_function": "Arts",
        "selection_criterion": "",
        "rivm_opt_in": "on",
    }
    mocker.patch('app.harrie5.plugins.zkvi_transform._SERVICE.retrieve', return_value=dossier)
    harrie4_session.json = request

    wait(4)

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    smimedecrypted_queue = queue.Queue()
    ecdecrypted_queue = queue.Queue()
    enriched_queue = queue.Queue()
    validated_queue = queue.Queue()
    encrypted_queue = queue.Queue()
    written_queue = queue.Queue()
    metrics_queue = queue.Queue()
    notifyerror_queue = queue.Queue()

    pre = len(read_vaccinations(backend_db))
    pre_audits = len(read_audit_trails(backend_db, admin['email']))
    pre_dossiers = len(read_dossiers(backend_db))
    pre_metrics = len(read_metrics(backend_db))

    t = Get(Vaccination, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DecryptSMIME(received_queue, smimedecrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not smimedecrypted_queue.empty()
    t.stop()

    t = DecryptEC(Vaccination, smimedecrypted_queue, ecdecrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not ecdecrypted_queue.empty()
    t.stop()

    t = Validate(Vaccination, ecdecrypted_queue, validated_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not validated_queue.empty()
    t.stop()

    t = Enrich(Vaccination, validated_queue, enriched_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not enriched_queue.empty()
    t.stop()

    t = Encrypt(Vaccination, enriched_queue, encrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not encrypted_queue.empty()
    t.stop()

    t = WriteVaccinations(Vaccination, encrypted_queue, written_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not written_queue.empty()
    t.stop()

    t = WriteMetrics(Vaccination, written_queue, metrics_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not metrics_queue.empty()
    t.stop()

    message = metrics_queue.get(timeout=1)
    metric_count = len(message.metrics)
    metrics_queue.put(message)

    t = Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue])
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    t.stop()

    assert not message.get_busy()
    assert not message.get_failed()

    post = len(read_vaccinations(backend_db))
    post_audits = len(read_audit_trails(backend_db, admin['email']))
    post_dossiers = len(read_dossiers(backend_db))
    post_metrics = len(read_metrics(backend_db))

    assert post == pre+1
    assert post_audits == pre_audits+2
    assert post_dossiers == pre_dossiers+1
    assert post_metrics == pre_metrics+metric_count

    config['DEFAULT']['app_name'] = orig_mode

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_invalid_smime(backend_db, admin, harrie4_session, wait, client_key):
    request = {
        "id": str(uuid4()),
        "synchronized_at": None,
        "synchronized": False,
        "registration": "some nonsense",
        "keyid_client": client_key['keyid'],
        "keyid_server": client_key['keyid']
    }
    harrie4_session.json = request

    wait(2)

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    smimedecrypted_queue = queue.Queue()
    metrics_queue = queue.Queue()
    notifyerror_queue = queue.Queue()

    pre = len(read_vaccinations(backend_db))
    pre_audits = len(read_audit_trails(backend_db, admin['email']))
    pre_dossiers = len(read_dossiers(backend_db))
    pre_metrics = len(read_metrics(backend_db))
    pre_failed = len(read_failed(backend_db))

    t = Get(Vaccination, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DecryptSMIME(received_queue, smimedecrypted_queue)
    wait()
    assert t.is_alive()
    assert not error_queue.empty()
    assert smimedecrypted_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, notifyerror_queue)
    wait()
    assert t.is_alive()
    assert metrics_queue.empty()
    assert not notifyerror_queue.empty()
    t.stop()

    t = Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue])
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    t.stop()

    post = len(read_vaccinations(backend_db))
    post_audits = len(read_audit_trails(backend_db, admin['email']))
    post_dossiers = len(read_dossiers(backend_db))
    post_metrics = len(read_metrics(backend_db))
    post_failed = len(read_failed(backend_db))

    assert post == pre
    assert post_audits == pre_audits
    assert post_dossiers == pre_dossiers
    assert post_metrics == pre_metrics
    assert post_failed == pre_failed+1

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
def test_invalid_ec(vaccination_requests, backend_db, admin, harrie4_session, wait, client_key):
    vaccination_request = vaccination_requests[0]
    enc_vacc = encrypt_vaccination(vaccination_request, client_key)
    registration = encrypt_smime(enc_vacc)
    request = {
        "id": str(uuid4()),
        "synchronized_at": None,
        "synchronized": False,
        "registration": registration,
        "keyid_client": "some nonsense",
        "keyid_server": client_key['keyid']
    }
    harrie4_session.json = request

    wait(2)

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    smimedecrypted_queue = queue.Queue()
    ecdecrypted_queue = queue.Queue()
    metrics_queue = queue.Queue()
    notifyerror_queue = queue.Queue()

    pre = len(read_vaccinations(backend_db))
    pre_audits = len(read_audit_trails(backend_db, admin['email']))
    pre_dossiers = len(read_dossiers(backend_db))
    pre_metrics = len(read_metrics(backend_db))
    pre_failed = len(read_failed(backend_db))

    t = Get(Vaccination, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DecryptSMIME(received_queue, smimedecrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not smimedecrypted_queue.empty()
    t.stop()

    t = DecryptEC(Vaccination, smimedecrypted_queue, ecdecrypted_queue)
    wait()
    assert t.is_alive()
    assert not error_queue.empty()
    assert ecdecrypted_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, notifyerror_queue)
    wait()
    assert t.is_alive()
    assert metrics_queue.empty()
    assert not notifyerror_queue.empty()
    t.stop()

    t = Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue])
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    t.stop()

    post = len(read_vaccinations(backend_db))
    post_audits = len(read_audit_trails(backend_db, admin['email']))
    post_dossiers = len(read_dossiers(backend_db))
    post_metrics = len(read_metrics(backend_db))
    post_failed = len(read_failed(backend_db))

    assert post == pre
    assert post_audits == pre_audits
    assert post_dossiers == pre_dossiers
    assert post_metrics == pre_metrics
    assert post_failed == pre_failed+1

#pylint: disable=redefined-outer-name, too-many-arguments, too-many-statements, too-many-locals, line-too-long, invalid-name
@unittest.skip("This test is currently not working, needs further study.")
def test_writing_failed(vaccination_requests, backend_db, admin, harrie4_session, wait, client_key):
    orig_fields = config['Vaccination']['write_fields']
    config['Vaccination']['write_fields'] = "chumbawumba"
    vaccination_request = vaccination_requests[0]
    enc_vacc = encrypt_vaccination(vaccination_request, client_key)
    registration = encrypt_smime(enc_vacc)
    request = {
        "id": str(uuid4()),
        "synchronized_at": None,
        "synchronized": False,
        "registration": registration,
        "keyid_client": client_key['keyid'],
        "keyid_server": client_key['keyid']
    }
    harrie4_session.json = request

    wait(2)

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    smimedecrypted_queue = queue.Queue()
    ecdecrypted_queue = queue.Queue()
    metrics_queue = queue.Queue()
    notifyerror_queue = queue.Queue()
    validated_queue = queue.Queue()
    enriched_queue = queue.Queue()
    encrypted_queue = queue.Queue()
    written_queue = queue.Queue()

    pre = len(read_vaccinations(backend_db))
    pre_audits = len(read_audit_trails(backend_db, admin['email']))
    pre_dossiers = len(read_dossiers(backend_db))
    pre_metrics = len(read_metrics(backend_db))
    pre_failed = len(read_failed(backend_db))

    t = Get(Vaccination, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DecryptSMIME(received_queue, smimedecrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not smimedecrypted_queue.empty()
    t.stop()

    t = DecryptEC(Vaccination, smimedecrypted_queue, ecdecrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not ecdecrypted_queue.empty()
    t.stop()

    t = Validate(Vaccination, ecdecrypted_queue, validated_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not validated_queue.empty()
    t.stop()

    t = Enrich(Vaccination, validated_queue, enriched_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not enriched_queue.empty()
    t.stop()

    t = Encrypt(Vaccination, enriched_queue, encrypted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not encrypted_queue.empty()
    t.stop()

    t = WriteVaccinations(Vaccination, encrypted_queue, written_queue)
    wait()
    assert t.is_alive()
    assert not error_queue.empty()
    assert written_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, notifyerror_queue)
    wait()
    assert t.is_alive()
    assert metrics_queue.empty()
    assert not notifyerror_queue.empty()
    t.stop()

    t = Notify(Vaccination, in_queues=[metrics_queue, notifyerror_queue])
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    t.stop()

    post = len(read_vaccinations(backend_db))
    post_audits = len(read_audit_trails(backend_db, admin['email']))
    post_dossiers = len(read_dossiers(backend_db))
    post_metrics = len(read_metrics(backend_db))
    post_failed = len(read_failed(backend_db))

    assert post == pre
    assert post_audits == pre_audits
    assert post_dossiers == pre_dossiers
    assert post_metrics == pre_metrics
    assert post_failed == pre_failed+1

    config['Vaccination']['write_fields'] = orig_fields
