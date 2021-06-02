from typing import Union

import logging
import queue
import uuid

from datetime import datetime, timedelta

from app.harrie5.modules.thread import HarrieThread, SleeperThread
from app.harrie5.config import config


class Scheduler(HarrieThread, SleeperThread):
    def __init__(
            self,
            cls,
            error_queue: Union[queue.Queue, None],
            out_queue: Union[queue.Queue, None]
            ):
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.config_section = cls._config_section
        self.runtime = config[self.config_section]["vaccination_export_job"]
        self.start()

    def wait_for_configured_runtime(self):
        now = datetime.now()
        configured_run_time = datetime.strptime(self.runtime, '%H:%M:%S')
        configured_run_time = configured_run_time.replace(year=now.year,month=now.month,day=now.day)
        if (configured_run_time - now).total_seconds() <= 0:
            configured_run_time = configured_run_time + timedelta(days=1)

        wait_time = (configured_run_time - now).total_seconds()
        logging.info("Waiting for configured time: %s", configured_run_time)

        self.sleep(wait_time)

    def run(self):
        try:
            disabled = config[self.config_section].getboolean('disabled', fallback=False)
        except ValueError:
            disabled = False
        while not self.stop_event.is_set():
            if not disabled:
                self.wait_for_configured_runtime()
            message = self.cls(str(uuid.uuid4()), self.error_queue)
            self.out_queue.put(message)
            if disabled:
                self.sleep(30)
