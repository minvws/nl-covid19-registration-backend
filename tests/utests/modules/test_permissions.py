import logging

from queue import Queue
from uuid import uuid4

from app.harrie5.modules.permissions import CheckPermission
from app.harrie5.models.message import Message

def test_permission_false(mocker, caplog, wait):
    caplog.set_level(logging.DEBUG)

    class MockMessage(Message):

        def check_permission(self, _):
            return False, "test_error"

    in_queue = Queue()
    mocker.patch('app.harrie5.modules.permissions.DBThread.connection', return_value=False)
    thread = CheckPermission(Message, Queue(), in_queue, Queue())
    uid = uuid4()
    msg = MockMessage(uid, Queue(), {})
    thread.in_queue.put(msg)
    wait()
    error_msg = "#" + str(uid) + " failed"
    assert error_msg in caplog.text
    thread.stop()

def test_permission_true(mocker, caplog, wait):
    caplog.set_level(logging.DEBUG)

    class MockMessage(Message):

        def check_permission(self, _):
            return True, "test_error"

    in_queue = Queue()
    mocker.patch('app.harrie5.modules.permissions.DBThread.connection', return_value=False)
    thread = CheckPermission(Message, Queue(), in_queue, Queue())
    uid = uuid4()
    msg = MockMessage(uid, Queue(), {})
    thread.in_queue.put(msg)
    wait()
    error_msg = "#" + str(uid) + " passed"
    assert error_msg in caplog.text
    thread.stop()
