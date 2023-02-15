import pytest
from app.harrie5.modules.heartbeat import HeartBeat


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
@pytest.mark.usefixtures("fake_backend_db")
def test_heartbeat_no_connection(wait):
    thread = HeartBeat()
    wait()
    assert not thread.is_alive()


def test_heartbeat(backend_db, wait):
    thread = HeartBeat()
    sql = "SELECT COUNT(*) FROM processing_metrics WHERE source='HeartBeat';"
    count1 = 0
    with backend_db.cursor() as cursor:
        cursor.execute(sql)
        count1 = cursor.fetchone()[0]
    backend_db.commit()
    wait()
    count2 = 0
    with backend_db.cursor() as cursor:
        cursor.execute(sql)
        count2 = cursor.fetchone()[0]
    backend_db.commit()
    assert count1 < count2
    assert thread.is_alive()
    thread.stop()
    thread.wake()
    wait()
    assert not thread.is_alive()
