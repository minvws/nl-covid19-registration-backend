import logging
from app.harrie5.modules.administrators import AdminRegistration


def start(_stream_args: list = None):
    draad = None
    while True:
        if draad is None:
            # Initial startup or thread was dead, (re)start it
            draad = AdminRegistration()
        try:
            # Check if thread is still alive
            # To avoid hammering the system use a timeout.
            draad.check_timeout(timeout=0.5)
        except TimeoutError:
            # Thread died
            logging.warning("Thread died")
            del draad
            # Set draad to None so it will be started again
            draad = None
