import json
import uuid
from queue import Queue

import pytest

from app.harrie5.modules.dbget import DBGet, DBGetConfig
from app.harrie5.models.vaccinationredo import VaccinationRedo

@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
@pytest.mark.usefixtures('backend_db')
def test_db_get_fail(mocker, wait):
    mocker.patch('app.harrie5.modules.dbget.DBGetConfig.sql', return_value="SMELECT thing DROM base")
    thread = DBGet(VaccinationRedo, Queue(), Queue())
    wait()
    assert not thread.is_alive()

def test_db_get(backend_db, wait):
    error_queue = Queue()
    out_queue = Queue()
    thread = DBGet(VaccinationRedo, error_queue, out_queue)
    sql = """INSERT INTO vaccinations (external_id, lot_number, vaccine_name, applicator, agb_code,
        vaccination_location_postal_code_digits, payload, orig_message)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s);"""
    payload = {
        "test": "test"
    }
    jsoned = json.dumps(payload)
    uid = uuid.uuid4()
    with backend_db.cursor() as cur:
        cur.execute(sql, (uid, "1", "vaccine", "doctor", "1", "1", jsoned, jsoned))
    backend_db.commit()
    wait()
    thread.wake()
    new_msg = out_queue.get(timeout=1)
    assert new_msg.uuid == str(uid)
    assert new_msg.error_queue == error_queue
    assert new_msg.payload == payload
    assert thread.is_alive()
    wait()
    thread.stop()
    thread.wake()
    wait()
    assert not thread.is_alive()

def test_config_where_filter():
    conf = DBGetConfig()
    assert conf.get_where_filter(None, None) is None
    assert conf.get_where_filter('test', 'null') == "test is null"
    assert conf.get_where_filter('test', 'test') == "test='test'"

def test_config_sql():
    DBGetConfig()
    conf = DBGetConfig({
            'test': 'test'
        })
    assert "WHERE" in conf.sql
    assert "AND" not in conf.sql
    conf = DBGetConfig({
            'test': 'test',
            'test2': 'test2'
        })
    assert "WHERE" in conf.sql
    assert "AND" in conf.sql
    conf = DBGetConfig({
            'test': None
        })
    assert "WHERE" not in conf.sql
    assert "AND" not in conf.sql
