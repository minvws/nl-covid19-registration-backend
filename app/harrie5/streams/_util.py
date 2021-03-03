import logging


def monitor_threads(threads):
    for (name, (thread, (args, kwargs))) in threads.items():
        try:
            thread.check_timeout(timeout=0.0)
        except TimeoutError:
            logging.warning("Dead thread detected: %s", name)
            new_thread = type(thread)(*args, **kwargs)
            del thread
            threads[name] = (new_thread, new_thread.__initargs__)
            logging.warning("Thread %s was restarted", name)

def check_threads(threads):
    alive = False
    for (name, (thread, (_args, _kwargs))) in threads.items():
        try:
            thread.check_timeout(timeout=0.0)
            alive = True
            logging.debug("Waiting for thread %s to exit", name)
            break
        except TimeoutError:
            pass
    return alive
