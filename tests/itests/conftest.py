import os
import pytest

from requests import Session

from testcontainers.compose import DockerCompose
from testcontainers.postgres import PostgresContainer


HARRIE4_COMPOSE_PATH = 'tests/itests'

POSTGRES_USER = os.environ.get("TEST_POSTGRES_USER", "test")
POSTGRES_PASSWORD = os.environ.get("TEST_POSTGRES_PASSWORD", "test")
POSTGRES_DB = os.environ.get("TEST_POSTGRES_DB", "test")


# TODO: import backend_db structures
@pytest.fixture(scope='session', autouse=True)
def backend_db():
    print("\n Creating Postgresql Test database...")
    psql = PostgresContainer('postgres:11.3-alpine', user=POSTGRES_USER, password=POSTGRES_PASSWORD, dbname=POSTGRES_DB)
    print("\nStarting Postgresql Test database...")
    psql.start()
    print(" Running postgresql service on {}".format(psql.get_connection_url()))
    yield psql
    print("\nStopping Postgresql Test database...")
    psql.stop()


@pytest.fixture(scope='session', autouse=True)
def composer():
    # Create harrie4 docker container running a small testing application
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
    session = Session()
    session.verify = False
    yield session
    session.close()
