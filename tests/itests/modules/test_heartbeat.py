from time import sleep

from app.harrie5.modules.heartbeat import HeartBeat
import pytest
import psycopg2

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
    thread.stop()
