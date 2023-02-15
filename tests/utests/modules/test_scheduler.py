import queue

from app.harrie5.modules.scheduler import Scheduler
from app.harrie5.models.model import Model
from app.harrie5.config import config


class MockScheduler(Model):
    # pylint: disable=too-few-public-methods
    name = "export_to_redis_job"  # Used real job to make sure configuration is present


def test_scheduler(wait):
    out_queue = queue.Queue()
    error_queue = queue.Queue()
    config['scheduler']['disabled'] = "False"
    scheduler = Scheduler(MockScheduler, error_queue, out_queue)
    assert out_queue.qsize() == 0
    wait()
    scheduler.wake()
    wait()
    assert out_queue.qsize() == 1
    assert out_queue.get(block=False).error_queue == error_queue
    scheduler.stop()
    scheduler.wake()
