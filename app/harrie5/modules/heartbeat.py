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
        try:
            logging.debug('Heartbeat')
            self._start = time.time_ns()
            # Insert a single Heartbeat metric
            # fmt: off
            metric_sql = (
                "INSERT INTO processing_metrics "
                "(source, runtime) "
                "VALUES ('HeartBeat', %s)"
            )
            # fmt: on
            runtime = time.time_ns() - self._start
            self.db.execute_query(metric_sql, value_map=(runtime,))
            self._start = time.time_ns()
            # sleep for 2 minutes.
            self.sleep(self.interval)
        except Exception as error:
            raise Exception('ERROR: While inserting heartbeat data in backend_db') from error

    def run(self):
        while not self.stop_event.is_set():
            self.doprocess()
