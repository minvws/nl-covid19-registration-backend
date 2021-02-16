import logging
import time
from app.harrie5.modules.thread import DBThread

from app.harrie5.config import config


class HeartBeat(DBThread):
    def __init__(self):
        """Simple heartbeat check, insert a heartbeat record into the metrics table at a configurable interval."""
        super().__init__()
        self._start = None
        self.interval = int(config[self.name]['interval'])
        self.start()

    def doprocess(self):
        logging.debug('Heartbeat')
        self._start = time.time_ns()
        try:
            with self.connection.cursor() as cursor:
                # Insert a single Heartbeat metric
                # fmt: off
                metric_sql = (
                    "INSERT INTO processing_metrics "
                    "(source, runtime) "
                    "VALUES ('HeartBeat', %s)"
                )
                # fmt: on
                runtime = time.time_ns() - self._start
                cursor.execute(metric_sql, (runtime,))
                self._start = time.time_ns()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: While inserting heartbeat data in backend_db') from error
        else:
            # commit the inserts
            self.connection.commit()
            # sleep for 2 minutes.
            time.sleep(self.interval)

    def run(self):
        while True:
            self.doprocess()
