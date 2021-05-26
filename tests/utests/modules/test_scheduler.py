import queue

from datetime import datetime, timedelta
from time import sleep

from app.harrie5.modules.scheduler import Scheduler
from app.harrie5.config import config

class TestScheduler():
    # pylint: disable=too-few-public-methods
    name = "vaccination_export_job" # Used real job to make sure configuration is present

    def __init__(
        self,
        uuid,
        error_queue
        ):
        self.uuid = uuid
        self.error_queue = error_queue

def test_scheduler():
    out_queue = queue.Queue()
    error_queue = queue.Queue()
    scheduler = Scheduler(TestScheduler, error_queue, out_queue)
    runtime = datetime.now()  + timedelta(seconds=1)
    scheduler.runtime = runtime.strftime("%H:%M:%S")
    config['scheduler']['disabled'] = "False"
    scheduler.start()
    assert out_queue.qsize() == 0
    sleep(2)
    assert out_queue.qsize() == 1
    assert out_queue.get(block=False).error_queue == error_queue
