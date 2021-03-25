import logging
from app.harrie5.modules.administrators import AdminRegistration
from app.harrie5.streams.stream import Stream


def start(_stream_args: list = None):
    threads = [AdminRegistration()]

    threads = {t.name: (t, (None,None)) for t in threads}  # pylint: disable=no-member
    stream = Stream(threads)
    stream.run()
    return stream
