import logging
from queue import Queue
from uuid import uuid4

import pytest
from app.harrie5.modules.filter import Filter
from app.harrie5.models.model import Model


@pytest.fixture
def filt(model):
    in_queue = Queue()
    out_queue = Queue()
    thread = Filter(model, in_queue, out_queue, {})
    yield thread
    thread.stop()


def test_invalid_filter(filt, caplog):  # pylint: disable=redefined-outer-name
    caplog.set_level(logging.DEBUG)

    class FalseModel(Model):
        def filter(self, _):
            return False

    filt.process(FalseModel(uuid4(), Queue()))

    assert not "passes" in caplog.text


def test_valid_filter(filt, caplog):  # pylint: disable=redefined-outer-name
    caplog.set_level(logging.DEBUG)

    class TrueModel(Model):
        def filter(self, _):
            return True

    filt.process(TrueModel(uuid4(), Queue()))

    assert "passes" in caplog.text
