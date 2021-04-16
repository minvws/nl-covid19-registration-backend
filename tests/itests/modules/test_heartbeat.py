from time import sleep

import pytest
from app.harrie5.modules.heartbeat import HeartBeat

@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_heartbeat_no_connection(fake_backend_db):
    thread = HeartBeat()
    sleep(0.01)
    assert not thread.is_alive()

def test_heartbeat(backend_db):
    thread = HeartBeat()
    sql = "SELECT COUNT(*) FROM processing_metrics WHERE source='HeartBeat';"
    count1 = 0
    with backend_db.cursor() as cursor:
        cursor.execute(sql)
        count1 = cursor.fetchone()[0]
    backend_db.commit()
    sleep(2)
    count2 = 0
    with backend_db.cursor() as cursor:
        cursor.execute(sql)
        count2 = cursor.fetchone()[0]
    backend_db.commit()
    assert count1 < count2
    assert thread.is_alive()
    thread.stop()
    thread.wake()
    sleep(0.01)
    assert not thread.is_alive()
