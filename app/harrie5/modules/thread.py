import threading
import queue
import logging
import psycopg2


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

    def run(self):
        while True:
            logging.debug('Run start loop')
            message = self.inQueue.get()
            if message == 'stop':
                logging.debug('Stopping')
                self.outQueue.put(message)
                break
            logging.debug('Processing msg#{}'.format(message.id))
            try:
                message.moduleStart(self.name)
                self.process(message)
                self.outQueue.put(message)
                message.moduleStop(self.name)
            except Exception as ex:
                logging.debug(
                    'got exception "{}", msg#{}'.format(str(ex), message.id))
                message.setError(str(ex), ex.__traceback__)
            finally:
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
