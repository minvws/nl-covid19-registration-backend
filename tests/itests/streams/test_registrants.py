import random
import queue

import pytest
import psycopg2

from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.dbwriter import DatabaseUpdateWriter
from app.harrie5.modules.post import Post
from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.models.registrantrequest import RegistrantRequest

@pytest.fixture(autouse=True, scope='module')
def setup_config(module_mocker, harrie4_session):
    module_mocker.patch('app.harrie5.modules.get.HarrieSession', harrie4_session)
    module_mocker.patch('app.harrie5.modules.post.HarrieSession', harrie4_session)
    module_mocker.patch.object(RegistrantRequest, 'get_endpoint', new="echo")
    module_mocker.patch.object(RegistrantRequest, 'post_endpoint', new="echo")

@pytest.fixture(scope='module')
def random_uid():
    return random.randint(0,100)

def get_registrant(backend_db, uid):
    sql = "SELECT * FROM registrants WHERE external_id=%s;"
    with backend_db.cursor(cursor_factory = psycopg2.extras.RealDictCursor) as curr:
        curr.execute(sql, [uid])
        return curr.fetchone()

def get_all_registrants(backend_db):
    sql = "SELECT * FROM registrants;"
    with backend_db.cursor(cursor_factory = psycopg2.extras.RealDictCursor) as curr:
        curr.execute(sql)
        return curr.fetchall()

#pylint: disable=redefined-outer-name, line-too-long, invalid-name, cell-var-from-loop, too-many-locals
def test_insert_registrants(backend_db, harrie4_session, wait, random_uid):
    uid = random_uid
    request = {
        'id': uid,
        'email': 'test@test.nl',
        'is_admin': False,
        'created_by': None,
        'active': True
    }
    harrie4_session.json = request

    pre = len(get_all_registrants(backend_db))

    wait()

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    processed_queue = queue.Queue()
    posted_queue = queue.Queue()

    t = SimpleGet(RegistrantRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DatabaseUpdateWriter(RegistrantRequest, error_queue, received_queue, processed_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not processed_queue.empty()
    t.stop()

    message = processed_queue.get(timeout=1)
    message.post_result = ""
    harrie4_session.json = None
    processed_queue.put(message)

    t = Post(RegistrantRequest, error_queue, processed_queue, posted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not posted_queue.empty()
    t.stop()

    t = SetDone(RegistrantRequest, posted_queue, None)
    wait()
    assert t.is_alive()
    t.stop()

    expected = {
        'id': uid
    }

    assert message.post_result == expected

    registrant = get_registrant(backend_db, uid)
    assert registrant.pop("id") # We do not know or care what the id is

    expected = request
    expected['external_id'] = expected.pop('id')
    expected['permission_inspections'] = False
    expected['permission_inspections_until'] = None

    assert registrant == expected

    post =len(get_all_registrants(backend_db))
    assert post == pre+1

    assert uid not in message.worklist.items

#pylint: disable=redefined-outer-name, line-too-long, invalid-name, cell-var-from-loop, too-many-locals
def test_update_registrants(backend_db, harrie4_session, wait, random_uid):
    uid = random_uid
    request = {
        'id': uid,
        'email': 'test2@test.nl',
        'is_admin': True,
        'created_by': None,
        'active': True
    }
    harrie4_session.json = request
    pre = len(get_all_registrants(backend_db))

    wait()

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    processed_queue = queue.Queue()
    posted_queue = queue.Queue()

    t = SimpleGet(RegistrantRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DatabaseUpdateWriter(RegistrantRequest, error_queue, received_queue, processed_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not processed_queue.empty()
    t.stop()

    message = processed_queue.get(timeout=1)
    message.post_result = ""
    harrie4_session.json = None
    processed_queue.put(message)

    t = Post(RegistrantRequest, error_queue, processed_queue, posted_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not posted_queue.empty()
    t.stop()

    t = SetDone(RegistrantRequest, posted_queue, None)
    wait()
    assert t.is_alive()
    t.stop()

    expected = {
        'id': uid
    }

    assert message.post_result == expected

    registrant = get_registrant(backend_db, uid)
    assert registrant.pop("id") # We do not know or care what the id is

    expected = request
    expected['external_id'] = expected.pop('id')
    expected['permission_inspections'] = False
    expected['permission_inspections_until'] = None

    assert registrant == expected

    post = len(get_all_registrants(backend_db))
    assert post == pre

    assert uid not in message.worklist.items

#pylint: disable=redefined-outer-name, line-too-long, invalid-name, cell-var-from-loop, too-many-locals
def test_failed_registrants(backend_db, harrie4_session, wait):
    request = {
        'id': "NaN",
        'email': 'test2@test.nl',
        'is_admin': True,
        'created_by': None,
        'active': True
    }
    pre = len(get_all_registrants(backend_db))
    harrie4_session.json = request

    wait()

    error_queue = queue.Queue()
    received_queue = queue.Queue()
    processed_queue = queue.Queue()
    notify_error_queue = queue.Queue()

    t = SimpleGet(RegistrantRequest, error_queue, received_queue)
    t.wake()
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not received_queue.empty()
    t.stop()

    t = DatabaseUpdateWriter(RegistrantRequest, error_queue, received_queue, processed_queue)
    wait()
    assert t.is_alive()
    assert not error_queue.empty()
    assert processed_queue.empty()
    t.stop()

    t = ErrorHandler(error_queue, notify_error_queue)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    assert not notify_error_queue.empty()
    t.stop()

    message = notify_error_queue.get(timeout=1)
    notify_error_queue.put(message)

    t = SetFailed(RegistrantRequest, notify_error_queue, None)
    wait()
    assert t.is_alive()
    assert error_queue.empty()
    t.stop()

    post = len(get_all_registrants(backend_db))

    assert "NaN" not in message.worklist.items
    assert "NaN" in message.worklist.failed_items
    assert pre == post
