from unittest.mock import patch

import queue
import uuid
import psycopg2  #pylint: disable=unused-import #noqa: F401

import pytest

from app.harrie5.config import config
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.modules.write import WriteVaccinations
from app.harrie5.modules.error import ErrorHandler

from ...utils.regexmatcher import RegexMatcher

from ...resources.mock_prewrite_vaccinations import dossier_vaccination_write_entry_json

QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])

@pytest.fixture
def write_vaccinations():
    test_queue = queue.Queue()
    write_vac = WriteVaccinations(Vaccination, test_queue)
    yield write_vac
    write_vac.stop()

def vaccination_message(enc_json):
    return Vaccination(
        uuid=enc_json['uuid'],
        error_queue=queue.Queue(QUEUE_LIMIT),
        payload= enc_json['payload'],
        rsa_decrypted=enc_json['rsa_decrypted'],
        ec_decrypted=enc_json['ec_decrypted'],
        validations=enc_json['validations'],
        stage=enc_json['stage']
    )

@pytest.fixture
def dossier_vaccination():
    return vaccination_message(dossier_vaccination_write_entry_json)

# pylint: disable=redefined-outer-name
@patch('psycopg2.connect')
def test_write_message(mock_conn, write_vaccinations, monkeypatch, wait):
    mock_conn = mock_conn()
    cursor = mock_conn.cursor().__enter__()
    cursor.fetchall.return_value = []
    monkeypatch.setattr(WriteVaccinations, "connection", mock_conn)
    monkeypatch.setattr(write_vaccinations, "app_name", "BRBA")

    error_queue = queue.Queue()
    ErrorHandler(error_queue)
    message = Vaccination('1', error_queue, '')
    # TODO: all fields need to exist!
    message.ec_decrypted = {
        'note': 'Some text',
        'health_declaration_notes': 'Some health text',
        'type_of_identification': 'bsn',
        'bsn': '000009933',
    }

    write_vaccinations.process(message)

    wait()
    if message.error:
        print(message.exception)

    found_regex = cursor.execute.call_args[0][0] == RegexMatcher(r'^INSERT')
    assert found_regex, 'Expected an insert on cursor'

    no_errors = cursor.execute.call_args[0][0] != RegexMatcher(r'^insert into errors ')
    assert no_errors, 'Detected an insert on errors table'

    mock_conn.commit.assert_called()

# pylint: disable=redefined-outer-name
@patch('psycopg2.connect')
def test_write_message_zkvi(mock_conn, write_vaccinations, monkeypatch, wait):
    mock_conn = mock_conn()
    cursor = mock_conn.cursor().__enter__()
    cursor.fetchall.return_value = []
    monkeypatch.setattr(WriteVaccinations, "connection", mock_conn)
    monkeypatch.setattr(write_vaccinations, "app_name", "ZKVI")
    monkeypatch.setattr("app.harrie5.modules.write.json.dumps", lambda x: "a string")

    error_queue = queue.Queue()
    ErrorHandler(error_queue)
    message = Vaccination(str(uuid.uuid4()), error_queue, '')

    message.ec_decrypted = {
        'external_id': message.uuid,
        'type_of_identification': 'dossier_vaccination',
        'bsn': '000009933',
        'surname': 'TestUserSurname',
        'date_of_birth': '2000-05-06',
        'vaccine_name': 'COVID-19 VACCIN PFIZER INJVLST 0,3ML',
        'lot_number': 'EJ6788',
        'first_vaccination': '2021-04-20',
        'second_vaccination': None,
        'note': 'Some text',
        'health_declaration_notes': 'Some health text',
        'registrant': 'test@test.test',
        'registrant_name': 'test',
        'user_role': 'admin',
        'organisation': 'BRBA',
        'admin_email': 'testadmin@test.test',
        'admin_name': 'test admin'
    }

    write_vaccinations.process(message)

    wait()
    if message.error:
        print(message.exception)

    cursor.execute.assert_called()

    found_regex = cursor.execute.call_args_list[0][0][0] == RegexMatcher(r'^SELECT id, digest FROM public.vaccinations')
    assert found_regex, 'Expected duplicated digest check on vaccinations table'

    found_regex = cursor.execute.call_args_list[1][0][0] == RegexMatcher(r'^INSERT INTO vaccinations')
    assert found_regex, 'Expected an insert on cursor for vaccinations table'

    found_dossiers_insert = cursor.execute.call_args_list[2][0][0] == RegexMatcher(r'^INSERT INTO dossiers')
    assert found_dossiers_insert, 'Expected an insert on cursor for dossiers table'

    found_log_insert = cursor.execute.call_args_list[3][0][0] == RegexMatcher(r'^INSERT INTO audit_trails')
    assert found_log_insert, 'Expected an insert on cursor for audit_trails table'

    no_errors = cursor.execute.call_args[0][0] != RegexMatcher(r'^insert into errors ')
    assert no_errors, 'Detected an insert on errors table'

    mock_conn.commit.assert_called()

# pylint: disable=redefined-outer-name
@patch('psycopg2.connect')
def test_write_message_zkvi_full_data(mock_conn, write_vaccinations, monkeypatch, dossier_vaccination):
    mock_conn = mock_conn()
    cursor = mock_conn.cursor().__enter__()
    cursor.fetchall.return_value = []
    monkeypatch.setattr(WriteVaccinations, "connection", mock_conn)
    monkeypatch.setattr(write_vaccinations, "app_name", "ZKVI")
    monkeypatch.setattr("app.harrie5.modules.write.json.dumps", lambda x: "a string")

    write_vaccinations.process(dossier_vaccination)

    found_regex = cursor.execute.call_args_list[0][0][0] == RegexMatcher(r'^SELECT id, digest FROM public.vaccinations')
    assert found_regex, 'Expected duplicated digest check on vaccinations table'

    found_regex = cursor.execute.call_args_list[1][0][0] == RegexMatcher(r'^INSERT INTO vaccinations')
    assert found_regex, 'Expected an insert on cursor for vaccinations table'

    found_dossiers_insert = cursor.execute.call_args_list[2][0][0] == RegexMatcher(r'^INSERT INTO dossiers')
    assert found_dossiers_insert, 'Expected an insert on cursor for dossiers table'

    found_log_insert = cursor.execute.call_args_list[3][0][0] == RegexMatcher(r'^INSERT INTO audit_trails')
    assert found_log_insert, 'Expected an insert on cursor for audit_trails table'

    no_errors = cursor.execute.call_args[0][0] != RegexMatcher(r'^insert into errors ')
    assert no_errors, 'Detected an insert on errors table'

    mock_conn.commit.assert_called()
