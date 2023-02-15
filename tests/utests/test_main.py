import logging
from logging.handlers import SysLogHandler  # noqa: F401
import os

import pytest

from app.harrie5.__main__ import configure_application, available_streams, start_stream

DEFINED_STREAMS = ["account_requests", "administrators", "dummy", "inspections", "redo", "registrants", "vaccinations"]


def set_stream_arg(mocker, arg):
    mocker.patch('sys.argv', ["stream", arg])


@pytest.mark.skip("this tests generates loads of errors in the tests")
def test_service_logging(mocker):
    set_stream_arg(mocker, "vaccinations")
    os.environ['HARRIE_RUNNER'] = "service"
    logger = logging.getLogger()
    configure_application()
    assert len(logger.handlers) > 0
    found = False
    for handler in logger.handlers:
        if isinstance(handler, logging.StreamHandler):
            if hasattr(handler.stream, "name"):  # pylint: disable=no-member
                assert not 'stderr' in handler.stream.name  # pylint: disable=no-member
        if isinstance(handler, SysLogHandler):
            found = True
            break
    assert found
    logger.handlers.clear()
    os.environ['HARRIE_RUNNER'] = "test"


####
# TODO:
# We can't easily test the default logger, because pytest already defines some loghandlers.
# If we remove these, pytest starts outputting stuff we do not want, if we do not remove these,
# then the stdout loghandler is never added.
#
# This will probably require some sort of mock logger
###

# def test_default_logging(mocker):
#     set_stream_arg(mocker, "vaccinations")
#     os.environ['HARRIE_RUNNER'] = ""
#     logger = logging.getLogger()
#     logger.handlers = []
#     configure_application()
#     assert len(logger.handlers) > 0
#     found = False
#     for handler in logger.handlers:
#         if isinstance(handler, logging.StreamHandler): # using type here on purpose so we ignore _FileHandler which gets added by pytest # pylint: disable=line-too-long
#             if hasattr(handler.stream, "name") and 'stderr' in handler.stream.name:
#                 found = True
#     assert found


@pytest.mark.skip("this tests generates loads of errors in the tests")
def test_available_streams():
    streams = available_streams()
    for stream in DEFINED_STREAMS:
        assert stream in streams


@pytest.mark.skip("this tests generates loads of errors in the tests")
def test_invalid_stream(mocker):
    fake_stream = "AN_INVALID_STREAM"
    set_stream_arg(mocker, fake_stream)
    with pytest.raises(ValueError) as ex:
        configure_application()
        assert fake_stream in ex.message
    with pytest.raises(Exception) as ex:
        start_stream(fake_stream, [])
        assert fake_stream in ex.message
    logger = logging.getLogger()
    logger.handlers.clear()


@pytest.mark.skip("this tests generates loads of errors in the tests")
def test_valid_streams(mocker, capsys):
    for stream in DEFINED_STREAMS:
        set_stream_arg(mocker, stream)
        actual_stream, my_args = configure_application()
        assert actual_stream == stream
        assert my_args == []
    set_stream_arg(mocker, "dummy")
    stream, my_args = configure_application()
    start_stream(stream, my_args)  # We test with dummy so we don't use an actual running stream and get stuck
    output = capsys.readouterr()
    assert output.out.strip() == "Dummy says hi!"


@pytest.mark.skip("this tests generates loads of errors in the tests")
def test_help_arguments(mocker):
    mocker.patch('sys.argv', ["stream", "vaccinations", "-H"])
    _, my_args = configure_application()
    assert "-h" in my_args
    mocker.patch('sys.argv', ["stream", "vaccinations", "--streamhelp"])
    _, my_args = configure_application()
    assert "-h" in my_args
    logger = logging.getLogger()
    logger.handlers.clear()


@pytest.mark.skip("this tests generates loads of errors in the tests")
def test_invalid_config_arg(mocker, capsys):
    fake_config = "barriedive.config"
    mocker.patch('sys.argv', ["stream", "vaccinations", "-c", fake_config])
    with pytest.raises(SystemExit):
        configure_application()
    output = capsys.readouterr()
    assert f"can't open '{fake_config}'" in output.err
    fake_arg = "thisisarealargipromise"
    false_flag = "-hihihoho"
    mocker.patch('sys.argv', ["stream", "vaccinations", false_flag, fake_arg])
    with pytest.raises(SystemExit):
        configure_application()
    capsys.readouterr()
