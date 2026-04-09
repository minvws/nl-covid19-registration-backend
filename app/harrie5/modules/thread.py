import threading
import queue
import logging
import traceback
import time

from app.harrie5.config import config
from app.harrie5.exceptions.duplicatedigest_exception import DuplicateDigestException
from app.harrie5.modules.dbservice import DatabaseService


# pylint: disable=bad-option-value, too-many-instance-attributes
class HarrieThread(threading.Thread):
    """Extends threading,Thread to do some general setup that most modules(threads) in Harrie5 use."""

    def __new__(cls, *args, **kwargs):
        """Evil hack to get all arguments the constructor was called with
        into a inistantiated objects property.
        """
        new_thread = object().__new__(cls)
        new_thread.__dict__['__initargs__'] = (args, kwargs)
        return new_thread

    # pylint: disable=too-many-arguments, line-too-long
    def __init__(
        self,
        in_queue=None,
        out_queue=None,
        loop_function=None,
        loop_timeout=None,
        set_finished=True,
        error_queue=None,
        out_queue_timeout=None,
    ):
        super().__init__(daemon=True)
        self._constructarrgs = [in_queue, out_queue]
        self.in_queue = in_queue
        self.name = self.__class__.__name__
        self.stop_event = threading.Event()
        self.logging = logging.getLogger("HarrieThread({})".format(self.name))
        logging.debug('Starting module %s', self.name)
        self._out_queue = out_queue
        self.loop_function = loop_function
        self.loop_timeout = loop_timeout if loop_function else None
        self.set_finished = set_finished
        self.error_queue = error_queue
        self.out_queue_timeout = out_queue_timeout
        self.interval = 1
        self.sleep_cond = threading.Condition()

    def process(self, message):
        pass

    def generate_notification(self, exception, message):
        message.error = exception
        message.notification = str(exception)
        if self.error_queue:
            self.error_queue.put(message)
        elif message.error_queue:
            message.error_queue.put(message)  # backwards-compatible

    def run(self):
        while not self.stop_event.is_set():
            try:
                message = self.in_queue.get(timeout=self.loop_timeout)
                if message == 'stop':
                    self.logging.debug('Stopping')
                    break
                self.logging.debug('Processing %s#%s', message.__class__.__name__, message.uuid)
                try:
                    message.module_start(self.name)
                    message.set_processing(self.name)
                    self.process(message)  # pylint: disable=not-callable
                    if self.set_finished:
                        message.set_finished(self.name)
                    message.module_stop(self.name)
                    self.put_on_out_queue(message)
                except DuplicateDigestException as exception:
                    logging.debug("Creating duplicate digest notification")
                    self.generate_notification(exception, message)
                except Exception as exception:  # pylint: disable=broad-except
                    # This catches almost any thread, when we're debugging, print the stacktrace
                    logging.debug(traceback.format_exc())
                    # pylint: disable=line-too-long
                    self.logging.error(
                        "An exception occured while processing %s#%s': %s",
                        message.__class__.__name__,
                        message.uuid,
                        str(exception),
                    )
                    self.generate_notification(exception, message)
                finally:
                    self.in_queue.task_done()
            except queue.Empty:
                pass
            if self.loop_function:
                self.loop_function()

    # method allows override when message should be filtered or not even put on out_queue at all
    def put_on_out_queue(self, message):
        if self._out_queue is not None and message not in self._out_queue.queue:
            self._out_queue.put(message)

    def wait_for_empty_out_queue(self, curcount: int, interval_max: int):
        if self._out_queue is not None and curcount < (self._out_queue.qsize() + 100):
            # If there are fewer messages waiting than
            # currently in the queue, wait for the queue
            # to clear first
            startwait = time.time()
            self.interval = min(self.interval * 2, interval_max)
            while (time.time() - startwait) < self.interval:
                if self._out_queue.qsize() == 0:
                    break
                # Sleep a little so other threads may start.
                self.sleep(0.5)
                if self.stop_event.is_set():
                    break
        else:
            self.interval = 1

    def check_timeout(self, timeout):
        self.join(timeout=timeout)
        if self.is_alive():
            return True
        if self.stop_event.is_set():
            return False

        self.logging.debug('Thread %s stopped', self.name)
        raise TimeoutError

    def stop(self):
        logging.debug('Stopping thread %s cleanly', self.name)
        self.stop_event.set()
        if self.in_queue:
            self.in_queue.put("stop")

    def sleep(self, timeout):
        self.sleep_cond.acquire()
        self.sleep_cond.wait(timeout)
        self.sleep_cond.release()

    def wake(self):
        self.sleep_cond.acquire()
        self.sleep_cond.notify_all()
        self.sleep_cond.release()


class DBThread(HarrieThread):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.dbconfig = config['database']
        self._db: DatabaseService = None

    @property
    def db(self):  # pylint: disable=invalid-name
        if self._db is None:
            self._db = DatabaseService()
        return self._db
