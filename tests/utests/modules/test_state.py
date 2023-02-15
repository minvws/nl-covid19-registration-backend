from queue import Queue
from uuid import uuid4

import pytest

from app.harrie5.modules.state import SetDone, SetFailed
from app.harrie5.models.message import Message


@pytest.fixture
def mock_message():
    class MockMessage(Message):
        def __init__(self):
            super().__init__(uuid4(), Queue(), {})
            self.done = False
            self.failed = False

        def set_done(self):
            self.done = True

        def set_failed(self):
            self.failed = True

    return MockMessage()


def test_set_done(mock_message, wait):  # pylint: disable=redefined-outer-name
    assert mock_message.done is False
    in_queue = Queue()
    thread = SetDone(Message, in_queue, Queue())
    in_queue.put(mock_message)
    wait()
    assert mock_message.done is True
    thread.stop()


def test_set_failed(mock_message, wait):  # pylint: disable=redefined-outer-name
    assert mock_message.failed is False
    in_queue = Queue()
    thread = SetFailed(Message, in_queue, Queue())
    in_queue.put(mock_message)
    wait()
    assert mock_message.failed is True
    thread.stop()
