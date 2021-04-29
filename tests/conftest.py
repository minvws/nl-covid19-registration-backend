from uuid import uuid4
from queue import Queue
from time import sleep

import pytest
from app.harrie5.config import config
from app.harrie5.models.model import Model

# TODO: For all files read other config file if harrie5-test.conf exists. (Which probably should exists...)
with open('harrie5.conf', 'r') as conf:
    config.read_file(conf)

@pytest.fixture
def model():
    return Model(str(uuid4()), Queue())

@pytest.fixture(scope='session')
def wait():
    def test_wait(mult=1):
        default_wait = 0.05
        if "test_default_wait" in config['DEFAULT']:
            default_wait = float(config['DEFAULT']['test_default_wait'])
        sleep(default_wait * mult)
    return test_wait
