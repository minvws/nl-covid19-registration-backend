from queue import Queue

import pytest

from app.harrie5.modules.notify import Notify
from app.harrie5.exceptions.nosyncexception import NoSyncException
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.models.model import Model
from app.harrie5.models.classproperty import classproperty

def test_notify_no_queue(wait):
    thread = Notify(Vaccination, [])
    wait()
    assert not thread.is_alive()

def test_notify_empty_queue(wait):
    thread = Notify(Vaccination, [Queue()])
    wait()
    assert thread.is_alive()
    thread.stop()

def test_notify_remove_queue_single(wait):
    in_queue = Queue()
    thread = Notify(Vaccination, [in_queue])
    assert in_queue in thread.queues
    in_queue.put("stop")
    wait()
    assert in_queue not in thread.queues
    assert not thread.is_alive()

def test_notify_remove_queue_multi(wait):
    in_queue = Queue()
    thread = Notify(Vaccination, [in_queue, Queue()])
    assert in_queue in thread.queues
    in_queue.put("stop")
    wait()
    assert in_queue not in thread.queues
    assert thread.is_alive()
    thread.stop()

class MockModel(Model):

    @classproperty
    def config(cls) -> str: #pylint: disable=no-self-argument
        return {
            'api_post_sync': "/echo?key=success&value=False"
        }

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_notify_failed(mocker, model, caplog, harrie4_session, wait):
    in_queue = Queue()
    mocker.patch('app.harrie5.modules.notify.HarrieSession', harrie4_session)
    thread = Notify(MockModel, [in_queue])
    assert not model.error
    in_queue.put(model)
    wait()
    assert model.error
    in_queue.put(model)
    wait()
    assert str(model.uuid) in caplog.text
    assert thread.is_alive()
    thread.stop()

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_notify_process(mocker, model, harrie4_session):
    mocker.patch('app.harrie5.modules.notify.HarrieSession', harrie4_session)
    thread = Notify(MockModel, [Queue()])
    assert not thread.api_notification
    with pytest.raises(Exception) as ex:
        thread.process(model)
    assert str(model.uuid) in repr(ex)
    thread.api_sync = "/echo?key=success&value=True"
    thread.process(model)
    thread.api_notification = "/echo"
    thread.process(model)
    model.notification = "test"
    model.ec_decrypted = {
        'date_of_birth': '2020-12-12',
        'surname': 'test',
        'note': 'test',
    }
    model.registrant = 'test'
    model.datetime = '2020-12-12T23:59:59'
    model.source = 'test'
    model.row_number = 0
    model.filename = 'test'
    thread.process(model)
    assert thread.is_alive()
    thread.stop()

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_notify_process_html(mocker, model, harrie4_session):
    mocker.patch('app.harrie5.modules.notify.HarrieSession', harrie4_session)
    thread = Notify(MockModel, [Queue()])
    assert not thread.api_notification
    with pytest.raises(Exception) as ex:
        thread.process(model)
    assert str(model.uuid) in repr(ex)
    thread.api_sync = "/echo?key=success&value=True"
    thread.process(model)
    thread.api_notification = "/echo"
    thread.process(model)
    model.notification = "<html><title>something went wrong</title><body>test</body></html>"
    model.ec_decrypted = {
        'date_of_birth': '2020-12-12',
        'surname': 'test',
        'note': 'test',
    }
    model.registrant = 'test'
    model.datetime = '2020-12-12T23:59:59'
    model.source = 'test'
    model.row_number = 0
    model.filename = 'test'
    thread.process(model)
    assert thread.is_alive()
    thread.stop()

def test_notify_nosync(mocker, model, harrie4_session):
    mocker.patch('app.harrie5.modules.notify.HarrieSession', harrie4_session)
    thread = Notify(MockModel, [Queue()])
    with pytest.raises(Exception):
        thread.process(model)
    model.error = Exception("test")
    with pytest.raises(Exception):
        thread.process(model)
    model.error = NoSyncException("test")
    thread.process(model)
    assert thread.is_alive()
    thread.stop()
