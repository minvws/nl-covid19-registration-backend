import os
import psycopg2

import pytest

from testcontainers.compose import DockerCompose
from testcontainers.postgres import PostgresContainer

from app.harrie5.config import config
from app.harrie5.utils.api import HarrieSession

HARRIE4_COMPOSE_PATH = 'tests/itests'

POSTGRES_USER = os.environ.get("TEST_POSTGRES_USER", "test")
POSTGRES_PASSWORD = os.environ.get("TEST_POSTGRES_PASSWORD", "test")
POSTGRES_DB = os.environ.get("TEST_POSTGRES_DB", "backend_db")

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
@pytest.fixture(scope='session')
def backend_db_container():
    print("\n Creating Postgresql Test database...")
    psql = PostgresContainer('postgres:11.3-alpine', user=POSTGRES_USER, password=POSTGRES_PASSWORD, dbname=POSTGRES_DB)
    print("\nStarting Postgresql Test database...")
    psql.start()
    print(" Running postgresql service on {}".format(psql.get_connection_url()))
    backend_db_config(psql)
    yield psql
    print("\nStopping Postgresql Test database...")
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

@pytest.fixture(scope='session')
def composer():
    """Create harrie4 docker container running a small testing application"""
    print("\n Creating all composer services...")
    compose = DockerCompose(HARRIE4_COMPOSE_PATH)
    print("\n Starting all composer services...")
    compose.start()

    host = compose.get_service_host("mock-harrie4", 8000)
    port = compose.get_service_port("mock-harrie4", 8000)
    print(" Running harrie4 service on {}:{}".format(host, port))

    stdout, stderr = compose.get_logs()
    print("\n Printing compose log: ")
    print(stdout.decode())

    yield compose

    stdout, stderr = compose.get_logs()
    print("\n Printing compose log: ")
    print(stderr.decode())
    print("\n Stopping all composer services...")

    compose.stop()


@pytest.fixture(scope='session', autouse=True)
def harrie4_session():
    session = HarrieSession()
    session.verify = False
    yield session
    session.close()
