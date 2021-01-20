import sys
import threading
import queue
import logging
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
        self.__itemlist[key]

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
        newThread = object().__new__(cls)
        newThread.__dict__['__initargs__'] = (args, kwargs)
        return newThread

    def __init__(self, inQueue=None, outQueue=None):
        super().__init__(daemon=True)
        self._constructarrgs = [inQueue, outQueue]
        self.inQueue = inQueue
        self.name = self.__class__.__name__
        logging.debug('Starting module {}'.format(self.name))
        if outQueue is None:
            self.outQueue = queue.Queue(int(config['main']['queuelimit']))
        else:
            self.outQueue = outQueue

    def processing(self, uuid):
        with Singleton.get_instance() as mylist:
            mylist[uuid] = self.name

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
            message = self.inQueue.get()
            if message == 'stop':
                logging.debug('Stopping')
                self.outQueue.put(message)
                break
            logging.debug('Processing msg#{}'.format(message.uuid))
            try:
                message.moduleStart(self.name)
                self.processing(message.uuid)
                self.process(message)
                self.finished(message.uuid)
                self.outQueue.put(message)
                message.moduleStop(self.name)
            except Exception as ex:
                # This catches almost any thread, when we're debugging, print the stacktrace
                if config['main']['loglevel'].upper() == 'DEBUG':
                    import traceback

                    traceback.print_exc(file=sys.stderr)
                logging.debug('got exception "{}", msg#{}'.format(str(ex), message.uuid))
                message.error = str(ex)
            finally:
                self.inQueue.task_done()

    def check_timeout(self, timeout):
        self.join(timeout=timeout)
        if self.is_alive():
            return

        logging.debug('Thread {} stopped'.format(self.name))
        raise TimeoutError


class DBThread(HarrieThread):
    def __init__(self, inQueue=None, outQueue=None):
        super().__init__(inQueue, outQueue)
        self.dbconfig = config['database']
        self._connection = None

    @property
    def connection(self):
        if self._connection is None:
            # Get relevant DB items from config
            # fmt: off
            self._connection = psycopg2.connect(
                **{
                    k: v
                    for k, v
                    in config['database'].items()
                    if k not in config.defaults()
                })
            # fmt: on
        return self._connection
