import queue
import pytest
import psycopg2.extras
from app.harrie5.models.vaccinebatchsync import VaccineBatchSync
from app.harrie5.modules.dbwriter import DatabaseWriter
from app.harrie5.modules.post import Post
from app.harrie5.modules.dbreader import DatabaseReader
from app.harrie5.config import config

@pytest.fixture(autouse=True, scope='module')
def setup_config(module_mocker, harrie4_session):
    module_mocker.patch.object(VaccineBatchSync, 'post_endpoint', "echo")
    module_mocker.patch('app.harrie5.modules.post.HarrieSession', harrie4_session)
    orig_post = config['VaccineBatchSync']['api_post_sync_vaccine_batch']
    config['VaccineBatchSync']['api_post_sync_vaccine_batch'] = 'echo'
    yield
    config['Audits']['api_get_request'] = orig_post


def create_batches(database, batches):
    write_columns = [
        "hpk_code",
        "product_name",
        "lot_number",
        "entry_date",
        "expiration_date",
        "created_at",
        "synced"
    ]
    for batch in batches:
        with database.cursor() as cursor:

            sql = "INSERT INTO public.vaccine_batches " "({}) VALUES ({}) ".format(  # nosec
                ", ".join(write_columns), ', '.join(['%s'] * len(write_columns))
            )

            cursor.execute(sql, batch)
            database.commit()


def test_sync(backend_db, harrie4_session, wait):
    batches = [[
        "2924536",
        "COVID-19 VACCIN MODERNA INJVLST 0,5ML",
        "3004493",
        "2021-07-12",
        "2022-01-12",
        "2021-08-05 14:52:39",
        False
    ]]

    create_batches(backend_db, batches)
    harrie4_session.json = {
      "success": True
    }

    queue_limit = int(config['main']['queuelimit'])
    error_queue = queue.Queue()
    unsynched_batches = queue.Queue()
    synced_batches = queue.Queue(queue_limit)

    thread = DatabaseReader(VaccineBatchSync, error_queue, unsynched_batches)
    wait(2)
    assert error_queue.empty()
    assert not unsynched_batches.empty()
    thread.stop()

    thread = Post(VaccineBatchSync, error_queue, unsynched_batches, synced_batches)
    wait(2)
    assert error_queue.empty()
    assert not synced_batches.empty()
    assert thread.is_alive()
    thread.stop()

    thread = DatabaseWriter(VaccineBatchSync, error_queue, synced_batches)
    wait(2)
    assert error_queue.empty()
    thread.stop()

    # Checking updated batches
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT synced FROM public.vaccine_batches"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_batch = results[0]
        assert first_batch.get("synced")
