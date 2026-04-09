import queue
import uuid

import pytest

from app.harrie5.modules.error import ErrorHandler
from app.harrie5.models.message import Message


# pylint: disable=too-few-public-methods
class TestErrorMessage:

    query = "INSERT INTO test_data (data) VALUES (%s);"
    uuid = str(uuid.uuid4())
    error = "test"

    def query_log_error(self):
        return self.query, ["error handler test"]


@pytest.mark.usefixtures('backend_db')
def test_no_query(caplog, wait):
    error_queue = queue.Queue()
    in_queue = queue.Queue()
    mess = Message(str(uuid.uuid4()), error_queue, "error")
    thread = ErrorHandler(in_queue)
    in_queue.put(mess)
    wait()
    assert str(mess.uuid) in caplog.text
    assert thread.is_alive()
    thread.stop()


###
# It is impossible for pytest to assert on exceptions raised by threads
# The only way to do this would be to create a new type of thread
# which can store raised exceptions in a variable.
# This would require a mass refactor, should probably discuss

# What we can do however, is cause the exception and check whether the thread has died.
# While we can not test for any specific exception, we can be sure an exception occured


# TODO: assert for exceptions
###
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
@pytest.mark.usefixtures('backend_db')
def test_invalid_query(wait):
    in_queue = queue.Queue()
    mess = TestErrorMessage()
    mess.query = "INSERT INTO chuggachugga VALUES (choochoo)"
    thread = ErrorHandler(in_queue)
    in_queue.put(mess)
    wait()
    assert not thread.is_alive()


def test_vaccination(backend_db):
    out_queue = queue.Queue()
    in_queue = queue.Queue()
    mess = TestErrorMessage()
    pre = 0
    sql = "SELECT COUNT(*) FROM test_data;"
    with backend_db.cursor() as cursor:
        cursor.execute(sql)
        pre = cursor.fetchone()[0]
    thread = ErrorHandler(in_queue, out_queue)
    in_queue.put(mess)
    ret = out_queue.get(True, 3)
    assert mess == ret
    post = 0
    with backend_db.cursor() as cursor:
        cursor.execute(sql)
        post = cursor.fetchone()[0]
    assert post > pre
    thread.stop()


@pytest.mark.usefixtures('backend_db')
def test_no_out_queue(wait):
    in_queue = queue.Queue()
    thread = ErrorHandler(in_queue, queue.Queue())
    in_queue.put(Message(str(uuid.uuid4()), queue.Queue(), "error"))
    wait()
    assert thread.is_alive()
    thread.stop()
