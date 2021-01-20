import logging
from app.harrie5.modules.administrators import AdminRegistration


def start():
    t = None
    while True:
        if t is None:
            # Initial startup or thread was dead, (re)start it
            t = AdminRegistration()
        try:
            # Check if thread is still alive
            # To avoid hammering the system use a timeout.
            t.check_timeout(timeout=0.5)
        except TimeoutError:
            # Thread died
            logging.warning("Thread died")
            del t
            # Set t to None so it will be started again
            t = None
