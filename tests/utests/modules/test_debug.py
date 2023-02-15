import logging
from queue import Queue
from app.harrie5.modules.debug import Debug


def test_debug(caplog, model, wait):
    caplog.set_level(logging.DEBUG)
    queue1 = Queue()
    queue2 = Queue()
    thread_name = "TestDebug"
    thread = Debug(model, queue1, queue2, thread_name)
    thread.process(model)
    wait()
    assert thread.is_alive()
    assert "Model" in caplog.text
    assert str(model.uuid) in caplog.text
    assert thread_name in caplog.text
    thread.stop()
