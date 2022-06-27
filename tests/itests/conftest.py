import os
import threading

import redis

import psycopg2

import pytest

from testcontainers.compose import DockerCompose
from testcontainers.postgres import PostgresContainer
from testcontainers.redis import RedisContainer

from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession
from app.harrie5.services.hsm.hardware_security_module import HarrieCryptoServer

HARRIE4_COMPOSE_PATH = 'tests/itests'

POSTGRES_USER = os.environ.get("TEST_POSTGRES_USER", "test")
POSTGRES_PASSWORD = os.environ.get("TEST_POSTGRES_PASSWORD", "test")
POSTGRES_DB = os.environ.get("TEST_POSTGRES_DB", "backend_db")

PRINT_MSG = False

def debug(msg, show: bool):
    if show:
        print(msg)

def backend_db_config(psql):
    """Overwrites the database config to work with the test container"""
    config['database'] = {
        'host': psql.get_container_host_ip(),
        'port': psql.get_exposed_port(psql.port_to_expose),
        'user': POSTGRES_USER,
        'password': POSTGRES_PASSWORD,
        'database': POSTGRES_DB
    }

# pylint: disable=redefined-outer-name
@pytest.fixture(scope='session', autouse=True)
def backend_db_container():
    debug("\n Creating Postgresql Test database...", PRINT_MSG)
    psql = PostgresContainer('postgres:11.3-alpine', user=POSTGRES_USER, password=POSTGRES_PASSWORD, dbname=POSTGRES_DB)
    debug("\nStarting Postgresql Test database...", PRINT_MSG)
    psql.start()
    debug(" Running postgresql service on {}".format(psql.get_connection_url()), PRINT_MSG)
    config['database'] = {
        'host': psql.get_container_host_ip(),
        'port': psql.get_exposed_port(psql.port_to_expose),
        'user': POSTGRES_USER,
        'password': POSTGRES_PASSWORD,
        'database': POSTGRES_DB
    }

    print(" Running postgresql service on {}".format(psql.get_connection_url()))
    backend_db_config(psql)
    yield psql
    debug("\nStopping Postgresql Test database...", PRINT_MSG)
    psql.stop()

# pylint: disable=redefined-outer-name
@pytest.fixture(scope='session')
def backend_db_connection(backend_db_container):
    conn = psycopg2.connect(
        dbname=backend_db_container.POSTGRES_DB,
        user=backend_db_container.POSTGRES_USER,
        password=backend_db_container.POSTGRES_PASSWORD,
        port=backend_db_container.get_exposed_port(backend_db_container.port_to_expose),
        host=backend_db_container.get_container_host_ip()
    )
    conn.commit()
    yield conn
    conn.close()

##
# This way of creating the database is terrible, but it's the only way we can with the current
# container setup.
#
# TODO: Manually create a Postgres container (as we did for harrie4) so we can setup the db properly
##
@pytest.fixture(scope='session')
def backend_db(backend_db_connection):
    backend_db_connection.autocommit = True # We need to set this to autocommit to create the DB properly
    role_sql = "CREATE USER postgres;"
    cursor = backend_db_connection.cursor()
    cursor.execute(role_sql)
    cursor.close()
    sql_file = open('tests/itests/backend_db_merged.sql')
    cursor = backend_db_connection.cursor()
    cursor.execute(sql_file.read())
    cursor.close()
    sql_file.close()
    test_table = "CREATE TABLE test_data (id SERIAL PRIMARY KEY, data TEXT);"
    cursor = backend_db_connection.cursor()
    cursor.execute(test_table)
    cursor.close()
    backend_db_connection.autocommit = False
    return backend_db_connection

@pytest.fixture
def fake_backend_db(backend_db_container):
    """Overwrites the database config with nonsense data and sets it back after use"""
    config['database'] = {
        'host': 'localpost',
        'port': '0000',
        'user': 'faker',
        'password': 'itseemsyourethefakerhere',
        'database': 'faker'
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
        'ssl_enabled': False
    }

    print("Running postgresql service")
    yield redis_container
    debug("\nStopping Redis Test database...", PRINT_MSG)
    redis_container.stop()

@pytest.fixture
def redis_connection(redis_db_container):
    connection = redis.Redis(
        host = redis_db_container.get_container_host_ip(),
        port = redis_db_container.get_exposed_port(redis_db_container.port_to_expose)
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
def harrie4_config(composer):
    original = config['DEFAULT']['harrie4_host']
    url = "https://127.0.0.1:" + composer.get_service_port("mock-harrie4", 8000) + "/"
    config['DEFAULT']['harrie4_host'] = url
    yield config
    config['DEFAULT']['harrie4_host'] = original

@pytest.fixture(scope='module')
def harrie4_session(harrie4_config): # pylint: disable=unused-argument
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
    hsm_server = CryptoServerRunner()
    hsm_server.start()
    # print('Running hsm crypserver (PID: {})'.format(hsm_server.pid))
    yield hsm_server.hsm_server
    print("Stopping hsm crypto server...")
    hsm_server.stop()
    hsm_server.join()
