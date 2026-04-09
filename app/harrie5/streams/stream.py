import datetime
from threading import Event, Lock
import time
import logging
import signal
import sys

from app.harrie5.modules.dbget import DBGetRedo


class Stream:
    def __init__(self, threads: list = None, signals: list = None):
        self.stop_event = Event()
        self.final_stop = Event()
        self.lock = Lock()
        self.threads = threads
        if signals is not None:
            self.signals = signals
        else:
            self.signals = [signal.SIGABRT, signal.SIGHUP, signal.SIGINT, signal.SIGTERM]

    def __del__(self):
        if not self.stop_event.is_set():
            logging.debug("Stream object got deconstructed! Resetting signal handling")
            try:
                self.reset_signal_handling()
            except (ValueError, TypeError):
                logging.debug("Could not reset signal handling, probably not running in main thread")

    # using signal function signature - pylint: disable=unused-argument
    def handle_stop_signal(self, signalnum, frame):
        signalname = signal.Signals(signalnum).name  # pylint: disable=E1101
        acquired = self.lock.acquire(timeout=1)
        if not acquired:
            if signalnum == signal.SIGINT:
                logging.warning("Could not acquire lock but got possible second SIGINT, force-quitting")
                sys.exit()
            else:
                logging.debug("Failed to acquire lock for kill signal %s, ignoring", signalname)
        elif not self.stop_event.is_set():
            logging.warning("Kill signal %s received, shutting down all threads", signalname)
            self.stop_event.set()
            self.lock.release()
            self.stop_all_threads()
            self.final_stop.set()
            logging.info("All threads stopped, shutting down")
        elif signalnum == signal.SIGINT:
            self.lock.release()
            logging.warning("Got a SIGINT while shutting down, force-quitting using sys.exit")
            sys.exit()
        else:
            self.lock.release()
            logging.debug("Received another kill signal %s, ignoring", signalname)

    def stop_all_threads(self):
        for name, (thread, (_, _)) in self.threads.items():
            thread.stop()
        for name, (thread, (_, _)) in self.threads.items():
            while thread.is_alive():
                thread.wake()  # Wake up thread in case it's sleeping so we can close it properly
                logging.debug("Waiting for thread %s to die", name)
                thread.join(1.0)

    def setup_signal_handling(self):
        for sig in self.signals:
            signal.signal(sig, self.handle_stop_signal)
        logging.info("Set up signal handling")

    def reset_signal_handling(self):
        for sig in self.signals:
            signal.signal(sig, signal.SIG_DFL)
        logging.debug("Reset signal handling")

    def monitor_threads(self):
        for name, (thread, (args, kwargs)) in self.threads.items():
            try:
                if self.stop_event.is_set():
                    break
                thread.check_timeout(timeout=0.0)
            except TimeoutError:
                logging.warning("Dead thread detected: %s", name)
                if args is not None and kwargs is not None:
                    new_thread = type(thread)(*args, **kwargs)
                    new_args = new_thread.__initargs__
                else:
                    new_thread = type(thread)()
                    new_args = (None, None)
                del thread
                self.threads[name] = (new_thread, new_args)
                logging.warning("Thread %s was restarted", name)

    def run(self):
        self.setup_signal_handling()
        while not self.final_stop.is_set():
            self.monitor_threads()
            time.sleep(0.5)
        self.reset_signal_handling()


class RedoStream(Stream):
    def __init__(self, threads: list = None, signals: list = None):
        super().__init__(threads=threads, signals=signals)
        self.db_get_finished = False
        self.db_update_finished = False

    def monitor_threads(self):
        if self.db_get_finished and self.db_update_finished:
            logging.debug("Redo tool run finished, quitting..")
            self.stop_event.set()
            self.final_stop.set()
        for name, (thread, (args, kwargs)) in self.threads.items():
            try:
                if isinstance(thread, DBGetRedo) and thread.stop_event.is_set():
                    self.db_get_finished = True
                if thread.out_queue_timeout:
                    curr_time_min_timeout = datetime.datetime.now() - datetime.timedelta(
                        seconds=thread.out_queue_timeout
                    )
                    if thread.last_received_at <= curr_time_min_timeout:
                        self.db_update_finished = True
                if self.stop_event.is_set():
                    break
                thread.check_timeout(timeout=0.0)
            except TimeoutError:
                logging.warning("Dead thread detected: %s", name)
                if args is not None and kwargs is not None:
                    new_thread = type(thread)(*args, **kwargs)
                    new_args = new_thread.__initargs__
                else:
                    new_thread = type(thread)()
                    new_args = (None, None)
                del thread
                self.threads[name] = (new_thread, new_args)
                logging.warning("Thread %s was restarted", name)
