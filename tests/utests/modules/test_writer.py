from unittest.mock import patch

import queue
import time
import psycopg2  #pylint: disable=unused-import #noqa: F401

import pytest

from app.harrie5.models.vaccination import Vaccination
from app.harrie5.modules.write import WriteVaccinations
from app.harrie5.modules.error import ErrorHandler

from ...utils.regexmatcher import RegexMatcher


@pytest.fixture
def write_vaccinations():
    test_queue = queue.Queue()
    write_vac = WriteVaccinations(Vaccination, test_queue)
    yield write_vac
    write_vac.stop()

# pylint: disable=redefined-outer-name
@patch('psycopg2.connect')
def test_write_message(mock_conn, write_vaccinations, monkeypatch):
    mock_conn = mock_conn()
    cursor = mock_conn.cursor().__enter__()
    monkeypatch.setattr(WriteVaccinations, "connection", mock_conn)

    error_queue = queue.Queue()
    ErrorHandler(error_queue)
    message = Vaccination('1', error_queue, '')
    # TODO: all fields need to exist!
    message.ec_decrypted = {'note': b'Some text'}

    write_vaccinations.process(message)

    time.sleep(1)
    if message.error:
        print(message.exception)
    cursor.execute.assert_called_once()

    found_regex = cursor.execute.call_args[0][0] == RegexMatcher(r'^INSERT')
    assert found_regex, 'Expected an insert on cursor'

    no_errors = cursor.execute.call_args[0][0] != RegexMatcher(r'^insert into errors ')
    assert no_errors, 'Detected an insert on errors table'

    mock_conn.commit.assert_called()
