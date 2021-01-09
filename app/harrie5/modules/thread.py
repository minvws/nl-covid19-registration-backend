import threading
import queue
import logging
import psycopg2


class Singleton():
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


class Thread(threading.Thread):

    def __new__(cls, *args, **kwargs):
        """Evil hack to get all arguments the constructor was called with
        into a inistantiated objects property.
        """
        newThread = object().__new__(cls)
        newThread.__dict__['__initargs__'] = (args, kwargs)
        return newThread

    def __init__(self, inQueue=None, outQueue=None, config=None):
        super().__init__(daemon=True)
        self._constructarrgs = [inQueue, outQueue, config]
        self.inQueue = inQueue
        self.name = self.__class__.__name__
        logging.debug('Starting module {}'.format(self.name))
        self.queuelimit = 1000
        self._config = config
        if outQueue is None:
            if config is not None:
                self.queuelimit = int(config['main']['queuelimit'])
            self.outQueue = queue.Queue(self.queuelimit)
        else:
            self.outQueue = outQueue

    @property
    def config(self):
        if self._config is None:
            return None
        if self.name in self._config.sections():
            return self._config[self.name]
        return self._config

    def processing(self, uuid):
        with Singleton.get_instance() as mylist:
            mylist[uuid] = self.name

    def finished(self, uuid):
        with Singleton.get_instance() as mylist:
            if mylist[uuid] == self.name:
                # Only set empty if not picked up by another thread
                mylist[uuid] = ''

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
                self.outQueue.put(message)
                message.moduleStop(self.name)
            except Exception as ex:
                logging.debug(
                    'got exception "{}", msg#{}'.format(str(ex), message.uuid))
                message.setError(str(ex), ex.__traceback__)
            finally:
                self.finished(message.uuid)
                self.inQueue.task_done()

    def check_timeout(self, timeout):
        self.join(timeout=timeout)
        if self.is_alive():
            return True
        else:
            logging.debug('Thread {} stopped'.format(self.name))
            raise TimeoutError


class DBThread(Thread):
    def __init__(self, inQueue=None, outQueue=None, config=None):
        super().__init__(inQueue, outQueue, config)
        if config is not None:
            self.dbconfig = config['database']
        self._connection = None

    @property
    def connection(self):
        if self._connection is None:
            # Get relevant DB items from config
            self._connection = psycopg2.connect(**self.dbconfig)
        return self._connection
