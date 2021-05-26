from app.harrie5.modules.scheduler import Scheduler
from app.harrie5.modules.dbreader import DatabaseReaderInput
from app.harrie5.modules.redisexport import RedisExport
from app.harrie5.modules.error import ErrorHandler

from app.harrie5.streams.exportvaccinations import create_threads

def test_stream_setup(backend_db, mocker):
    # pylint: disable=unused-argument
    mocker.patch('app.harrie5.modules.redisexport.EncryptionService.get_pubkey', return_value="")

    threads = create_threads()

    assert isinstance(threads[0], Scheduler)
    assert isinstance(threads[1], DatabaseReaderInput)
    assert isinstance(threads[2], RedisExport)
    assert isinstance(threads[3], ErrorHandler)
