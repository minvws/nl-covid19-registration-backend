import time
import json
import uuid
from queue import Queue

from app.harrie5.modules.dbget import DBGet
from app.harrie5.models.message import Message
from app.harrie5.models.vaccinationredo import VaccinationRedo
import pytest

@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_db_get_fail(fake_backend_db):
    queue1 = Queue()
    queue2 = Queue()
    thread = DBGet(VaccinationRedo, queue1, queue2)
    time.sleep(0.01)
    assert not thread.is_alive()

def test_db_get(backend_db):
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
    time.sleep(0.01)
    thread.wake()
    new_msg = out_queue.get(timeout=1)
    assert new_msg.uuid == str(uid)
    assert new_msg.error_queue == error_queue
    assert new_msg.payload == payload
    assert thread.is_alive()
    time.sleep(0.01)
    thread.stop()
    thread.wake()
    time.sleep(0.01)
    assert not thread.is_alive()
