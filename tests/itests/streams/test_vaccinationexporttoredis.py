import pytest

from app.harrie5.config import config
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.redisexport import RedisExport
from app.harrie5.modules.scheduler import Scheduler
from app.harrie5.streams.exportvaccinationstoredis import create_threads


@pytest.mark.skip("this test consistently fails, due to potential race conditions")
def test_stream_setup(backend_db, mocker, wait):
    # pylint: disable=unused-argument

    config["scheduler"]["disabled"] = "False"
    config["vaccinations_export"]["identity_hash_secret_file"] = "resources/test/identity_hash.secret"
    threads = create_threads()
    wait()

    t0, t1, t2, t3 = threads  # pylint: disable=invalid-name

    assert isinstance(t0, Scheduler)
    assert t0.is_alive()
    t0.stop()
    t0.wake()
    wait()
    assert not t0.is_alive()

    assert isinstance(t1, DatabaseReaderInput)
    assert t1.is_alive()
    t1.stop()
    wait()
    assert not t1.is_alive()

    assert isinstance(t2, RedisExport)
    assert t2.is_alive()
    t2.stop()
    wait()
    assert not t2.is_alive()

    assert isinstance(t3, ErrorHandler)
    assert t3.is_alive()
    t3.stop()
    wait()
    assert not t3.is_alive()
