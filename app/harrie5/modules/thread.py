import sys
import threading
import queue
import logging
import traceback
import psycopg2

from app.harrie5.config import config


class Singleton:
    __instance = None
    __itemlist = {}

    @staticmethod
    def get_instance():
        if Singleton.__instance is None:
            with threading.Lock():
                if Singleton.__instance is None:
                    Singleton()
        return Singleton.__instance

    def __init__(self):
        if Singleton.__instance is None:
            Singleton.__instance = self
        else:
            raise Exception('Failed to get singleton!')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, exc_traceback):
        try:
            with threading.Lock():
                self.__instance = None
        finally:
            if exc_type:
                raise exc_type(exc_value).with_traceback(exc_traceback)

    def __setitem__(self, key, value):
        self.__itemlist[key] = value

    def __getitem__(self, key):
        return self.__itemlist[key]

    def __contains__(self, key):
        return key in self.__itemlist

    def __delitem__(self, key):
        # Delete item, without raising an exception
        val = self.__itemlist.pop(key, None)
        del val


class HarrieThread(threading.Thread):
    """Extends threading,Thread to do some general setup that most modules(threads) in Harrie5 use."""

    def __new__(cls, *args, **kwargs):
        """Evil hack to get all arguments the constructor was called with
        into a inistantiated objects property.
        """
        new_thread = object().__new__(cls)
        new_thread.__dict__['__initargs__'] = (args, kwargs)
        return new_thread

    def __init__(self, in_queue=None, out_queue=None):
        super().__init__(daemon=True)
        self._constructarrgs = [in_queue, out_queue]
        self.in_queue = in_queue
        self.name = self.__class__.__name__
        logging.debug('Starting module %s', self.name)
        if out_queue is None:
            self.out_queue = queue.Queue(int(config['main']['queuelimit']))
        else:
            self.out_queue = out_queue

    def processing(self, uuid):
        with Singleton.get_instance() as mylist:
            mylist[uuid] = self.name

    def process(self, message):
        pass

    def stop(self):
        pass

    def finished(self, uuid):
        with Singleton.get_instance() as mylist:
            if mylist[uuid] == self.name:
                # Only set empty if not picked up by another thread
                mylist[uuid] = None

    def work_in_progress(self, uuid):
        with Singleton.get_instance() as mylist:
            return uuid in mylist

    def work_done(self, uuid):
        with Singleton.get_instance() as mylist:
            del mylist[uuid]

    def run(self):
        while True:
            logging.debug('Run start loop')
            message = self.in_queue.get()
            if message == 'stop':
                logging.debug('Stopping')
                self.stop()
                self.out_queue.put(message)
                break
            logging.debug('Processing msg#%s', message.uuid)
            try:
                message.module_start(self.name)
                self.processing(message.uuid)
                self.process(message)  # pylint: disable=not-callable
                self.finished(message.uuid)
                self.out_queue.put(message)
                message.module_stop(self.name)
            except Exception as exception:  # pylint: disable=broad-except
                # This catches almost any thread, when we're debugging, print the stacktrace
                if config['main']['loglevel'].upper() == 'DEBUG':
                    traceback.print_exc(file=sys.stderr)
                logging.debug('got exception "%s", msg#%s', repr(exception), message.uuid)
                message.error = str(exception)
                message.notification = str(exception)
            finally:
                self.in_queue.task_done()

    def check_timeout(self, timeout):
        self.join(timeout=timeout)
        if self.is_alive():
            return

        logging.debug('Thread %s stopped', self.name)
        raise TimeoutError


class DBThread(HarrieThread):
    def __init__(self, in_queue=None, out_queue=None):
        super().__init__(in_queue, out_queue)
        self.dbconfig = config['database']
        self._connection = None

    @property
    def connection(self):
        if self._connection is None:
            # Get relevant DB items from config
            self._connection = psycopg2.connect(
                **{k: v for k, v in config['database'].items() if k not in config.defaults()}
            )
        return self._connection
