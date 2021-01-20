import logging


def monitor_threads(threads):
    for (name, (thread, (args, kwargs))) in threads.items():
        try:
            thread.check_timeout(timeout=0.0)
        except TimeoutError:
            logging.warning("Dead thread detected: {}".format(name))
            newThread = type(thread)(*args, **kwargs)
            del thread
            threads[name] = (newThread, newThread.__initargs__)
            logging.warning("Thread {} was restarted".format(name))
