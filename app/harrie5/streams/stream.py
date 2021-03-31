from threading import Event
import time
import logging
import signal

from app.harrie5.modules.thread import SleeperThread

class Stream:

    def __init__(self, threads: list=None, signals: list=None):
        self.stop_event = Event()
        self.final_stop = Event()
        self.threads = threads
        if signals is not None:
            self.signals = signals
        else:
            self.signals = [signal.SIGABRT, signal.SIGHUP, signal.SIGINT, signal.SIGTERM]

    def __del__(self):
        if not self.final_stop.is_set():
            logging.debug("Stream object got deconstructed! Resetting signal handling")
            try:
                self.reset_signal_handling()
            except (ValueError, TypeError):
                logging.debug("Could not reset signal handling, probably not running in main thread")

    def handle_stop_signal(self, signalnum, frame):
        signalname = signal.Signals(signalnum).name #pylint: disable=E1101
        if not self.stop_event.is_set():
            logging.warning("Kill signal %s received, shutting down all threads", signalname)
            self.stop_event.set()
            self.stop_all_threads()
            self.final_stop.set()
            logging.info("All threads stopped, shutting down")
        else:
            logging.debug("Received another kill signal %s, ignoring", signalname)

    def stop_all_threads(self):
        for (name, (thread, (_, _))) in self.threads.items():
            thread.stop()
        for (name, (thread, (_, _))) in self.threads.items():
            while thread.is_alive():
                if isinstance(thread, SleeperThread): # SleeperThreads are threads which may be sleeping for a long time
                    if thread.sleep_cond:
                        thread.sleep_cond.acquire()
                        thread.sleep_cond.notify_all() # We wake them up so they can properly close down
                        thread.sleep_cond.release()
                    else:
                        logging.warning("Was unable to wake up sleeper thread %s", name)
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
        for (name, (thread, (args, kwargs))) in self.threads.items():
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
