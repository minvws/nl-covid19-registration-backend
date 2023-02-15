import os
import threading
import redis
import pytest

from testcontainers.compose import DockerCompose
from testcontainers.redis import RedisContainer
from tests.conftest import debug, PRINT_MSG, backend_db_config

from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession
from app.harrie5.services.hsm.hardware_security_module import HarrieCryptoServer

HARRIE4_COMPOSE_PATH = 'tests/itests'

@pytest.fixture
def fake_backend_db(backend_db_container):
    """Overwrites the database config with nonsense data and sets it back after use"""
    config['database'] = {
        'host': 'localpost',
        'port': '0000',
        'user': 'faker',
        'password': 'itseemsyourethefakerhere',
        'database': 'faker',
    }
    yield
    backend_db_config(backend_db_container)


@pytest.fixture
def redis_db_container():
    redis_container = RedisContainer()
    redis_container.start()
    config['Redis'] = {
        'host': redis_container.get_container_host_ip(),
        'port': redis_container.get_exposed_port(redis_container.port_to_expose),
        'ssl_enabled': False,
    }

    print("Running postgresql service")
    yield redis_container
    debug("\nStopping Redis Test database...", PRINT_MSG)
    redis_container.stop()


@pytest.fixture
def redis_connection(redis_db_container):  # pylint: disable=redefined-outer-name
    connection = redis.Redis(
        host=redis_db_container.get_container_host_ip(),
        port=redis_db_container.get_exposed_port(redis_db_container.port_to_expose),
    )

    yield connection
    connection.close()


@pytest.fixture(scope='session', autouse=True)
def composer():
    """Create harrie4 docker container running a small testing application"""
    print("\n Creating all composer services...")
    compose = DockerCompose(HARRIE4_COMPOSE_PATH)
    debug("\n Starting all composer services...", PRINT_MSG)
    compose.start()

    host = compose.get_service_host("mock-harrie4", 8000)
    port = compose.get_service_port("mock-harrie4", 8000)
    debug(" Running harrie4 service on {}:{}".format(host, port), PRINT_MSG)

    stdout, stderr = compose.get_logs()
    debug("\n Printing compose log: ", PRINT_MSG)
    debug(stdout.decode(), PRINT_MSG)

    yield compose

    stdout, stderr = compose.get_logs()
    debug("\n Printing compose log: ", PRINT_MSG)
    debug(stderr.decode(), PRINT_MSG)
    debug("\n Stopping all composer services...", PRINT_MSG)

    compose.stop()


@pytest.fixture(scope='session')
def harrie4_config(composer):  # pylint: disable=redefined-outer-name
    original = config['DEFAULT']['harrie4_host']
    url = "https://127.0.0.1:" + composer.get_service_port("mock-harrie4", 8000) + "/"
    config['DEFAULT']['harrie4_host'] = url
    yield config
    config['DEFAULT']['harrie4_host'] = original


@pytest.fixture(scope='module')
def harrie4_session(harrie4_config):  # pylint: disable=unused-argument, disable=redefined-outer-name
    class InsecureSession(HarrieSession):

        json = None
        data = None

        def __init__(self):
            super().__init__()
            self.verify = False

        def get(self, url, **kwargs):
            if self.json:
                kwargs['json'] = self.json
            return super().get(url, **kwargs)

        def post(self, url, data=None, json=None, **kwargs):
            if self.json:
                json = self.json
            if self.data:
                data = self.data
            return super().post(url, data=data, json=json, **kwargs)

    session = InsecureSession
    yield session


class CryptoServerRunner(threading.Thread):
    def __init__(self):
        self.stdout = None
        self.stderr = None
        self.hsm_server = HarrieCryptoServer()
        threading.Thread.__init__(self, daemon=True)

    def run(self):
        self.hsm_server.run_server()

    def stop(self):
        self.hsm_server.stop()


@pytest.fixture(scope='session', autouse=True)
def hsm_cryptoserver():
    print('Starting hsm crypto server...')
    os.environ["SOFTHSM2_CONF"] = os.getcwd() + "/softhsm2.conf"
    hsm_server = CryptoServerRunner()
    hsm_server.start()
    # print('Running hsm crypserver (PID: {})'.format(hsm_server.pid))
    yield hsm_server.hsm_server
    print("Stopping hsm crypto server...")
    try:
        hsm_server.stop()
        hsm_server.join()
    except Exception as exception:  # pylint: disable=broad-except
        print(exception)
