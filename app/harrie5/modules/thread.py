import threading
import queue
import logging
import traceback
import psycopg2

from app.harrie5.config import config
from app.harrie5.exceptions.duplicatedigest_exception import DuplicateDigestException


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
    def __init__(self, in_queue=None, out_queue=None, loop_function=None, loop_timeout=None, set_finished=True, error_queue=None):
        super().__init__(daemon=True)
        self._constructarrgs = [in_queue, out_queue]
        self.in_queue = in_queue
        self.name = self.__class__.__name__
        self.stop_event = threading.Event()
        self.logging = logging.getLogger("HarrieThread({})".format(self.name))
        logging.debug('Starting module %s', self.name)
        if out_queue is None:
            self.out_queue = queue.Queue(int(config['main']['queuelimit']))
        else:
            self.out_queue = out_queue
        self.loop_function = loop_function
        self.loop_timeout = loop_timeout if loop_function else None
        self.set_finished = set_finished
        self.error_queue = error_queue

    def process(self, message):
        pass

    def generate_notification(self, exception, message):
        message.error = exception
        message.notification = str(exception)
        if self.error_queue:
            self.error_queue.put(message)
        elif message.error_queue:
            message.error_queue.put(message) # backwards-compatible

    def run(self):
        while not self.stop_event.is_set():
            try:
                message = self.in_queue.get(timeout = self.loop_timeout)
                if message == 'stop':
                    self.logging.debug('Stopping')
                    break
                self.logging.debug('Processing %s#%s', message.__class__.__name__, message.uuid)
                try:
                    message.module_start(self.name)
                    message.set_processing(self.name)
                    self.process(message) #pylint: disable=not-callable
                    if self.set_finished:
                        message.set_finished(self.name)
                    message.module_stop(self.name)
                    self.put_on_out_queue(message)
                except DuplicateDigestException as exception:
                    logging.debug("Creating duplicate digest notification")
                    self.generate_notification(exception, message)
                except Exception as exception: #pylint: disable=broad-except
                    # This catches almost any thread, when we're debugging, print the stacktrace
                    logging.debug(traceback.format_exc())
                    # pylint: disable=line-too-long
                    self.logging.error("An exception occured while processing %s#%s': %s", message.__class__.__name__, message.uuid, str(exception))
                    self.generate_notification(exception, message)
                finally:
                    self.in_queue.task_done()
            except queue.Empty:
                pass
            if self.loop_function:
                self.loop_function()

    # method allows override when message should be filtered or not even put on out_queue at all
    def put_on_out_queue(self, message):
        self.out_queue.put(message)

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


class DBThread(HarrieThread):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dbconfig = config['database']
        self._connection = None

    @property
    def connection(self):
        if self._connection is None:
            # Get relevant DB items from config
            self._connection = psycopg2.connect(**{k: v for k, v in config['database'].items() if k not in config.defaults()})
        return self._connection


class SleeperThread(threading.Thread):
    def __init__(self, daemon=True):
        super().__init__(daemon=daemon)
        self.sleep_cond = threading.Condition()

    def sleep(self, timeout):
        self.sleep_cond.acquire()
        self.sleep_cond.wait(timeout)
        self.sleep_cond.release()

    def wake(self):
        self.sleep_cond.acquire()
        self.sleep_cond.notify_all()
        self.sleep_cond.release()
