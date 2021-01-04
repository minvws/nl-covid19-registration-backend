
import queue
import logging
from datetime import datetime
from .thread import DBThread


class Error(DBThread):
    def __init__(self, inQueue=None, outQueue=None, config=None):
        if inQueue is None:
            self.queuelimit = 1000
            if config is not None:
                self.queuelimit = int(config['main']['queuelimit'])
            super().__init__(queue.Queue(self.queuelimit), outQueue, config)
        else:
            super().__init__()
        self.start()

    def process(self, message):
        logging.debug('Received msg#{}: {}'.format(message.id, message.error))
        with self.connection.cursor() as cursor:
            sql = 'insert into failed_jobs ({}) values ({})'.format(
                'uuid, failed_at, queue, err_msg, exception, payload',
                ', '.join(['%s']*6)
            )
            cursor.execute(
                sql, (
                    message.id,
                    datetime.now(),
                    message.stage,
                    message.error,
                    message.exception,
                    message.payload))
            self.connection.commit()

    def run(self):
        """Error uses a different run loop, to prevent loops.
        """
        while True:
            logging.debug('Run start loop')
            message = self.inQueue.get()
            if message == 'stop':
                logging.debug('Stopping')
                break
            logging.debug('Processing msg#{}'.format(message.id))
            try:
                self.process(message)
                if self.outQueue is not None:
                    self.outQueue.put(message)
            except Exception as ex:
                raise Exception(
                    'Fatal: An exception occurred while processing an error'
                    ).with_traceback(ex.__traceback__)
            finally:
                self.inQueue.task_done()
