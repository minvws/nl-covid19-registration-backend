import queue
import time
import uuid
import concurrent.futures

from app.harrie5.modules.error import ErrorHandler
from app.harrie5.models.message import Message
import pytest

class TestErrorMessage():

    query = "INSERT INTO test_data (data) VALUES (%s);"
    uuid = uuid.uuid4()
    error = "test"

    def query_log_error(self): 
        return self.query, ["error handler test"]

def test_no_query(backend_db):
    error_queue = queue.Queue()
    in_queue = queue.Queue()
    mess = Message(uuid.uuid4(), error_queue, "error")
    thread = ErrorHandler(in_queue)
    in_queue.put(mess)
    thread.stop()

'''
It is impossible for pytest to assert on exceptions raised by threads
The only way to do this would be to create a new type of thread
which can store raised exceptions in a variable.
This would require a mass refactor, should probably discuss

What we can do however, is cause the exception and check whether the thread has died.
While we can not test for any specific exception, we can be sure an exception occured

TODO: assert for exceptions
'''
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_invalid_query(backend_db):
    error_queue = queue.Queue()
    in_queue = queue.Queue()
    mess = TestErrorMessage()
    mess.query = "INSERT INTO chuggachugga VALUES (choochoo)"
    thread = ErrorHandler(in_queue)
    in_queue.put(mess)
    time.sleep(1)
    assert not thread.is_alive()

def test_vaccination(backend_db):
    error_queue = queue.Queue()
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
