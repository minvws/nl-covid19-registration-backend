import os
import threading
from signal import SIGINT, SIGABRT, SIGHUP, SIGTERM, signal, SIG_DFL

import pytest

from app.harrie5.streams.vaccinations import start

# if os.environ.get('HARRIE_RUNNER', None) == 'GITHUB_ACTION':
pytest.skip("This test is currently not working, needs further study.", allow_module_level=True)


def reset_signal_handlers():
    signal(SIGINT, SIG_DFL)
    signal(SIGABRT, SIG_DFL)
    signal(SIGHUP, SIG_DFL)
    signal(SIGTERM, SIG_DFL)


# pylint: disable=redefined-outer-name
def signal_test(signal, wait):
    pid = os.getpid()

    def send_kill():
        wait()
        os.kill(pid, signal)

    thread = threading.Thread(target=send_kill)
    thread.daemon = True
    thread.start()

    stream = start()

    for (_, (thread, (_, _))) in stream.threads.items():
        assert not thread.is_alive()
    assert stream.stop_event.is_set()
    assert stream.final_stop.is_set()


def test_signal_int(wait):
    signal_test(SIGINT, wait)


def test_signal_abrt(wait):
    signal_test(SIGABRT, wait)


def test_signal_hup(wait):
    signal_test(SIGHUP, wait)


def test_signal_term(wait):
    signal_test(SIGTERM, wait)
