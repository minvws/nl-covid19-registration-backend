import os
from queue import Queue
from time import sleep
from uuid import uuid4

import psycopg2
import pytest
from testcontainers.postgres import PostgresContainer

from app.harrie5.config import config
from app.harrie5.models.model import Model
from app.harrie5.services.bsn.mock_services import BSNOpvragenMock
from app.harrie5.utils.vaccinebatches import VaccinationBatch

from .resources.mock_row_data import mock_vaccinebatches_data

POSTGRES_USER = os.environ.get("TEST_POSTGRES_USER", "test")
POSTGRES_PASSWORD = os.environ.get("TEST_POSTGRES_PASSWORD", "test")
POSTGRES_DB = os.environ.get("TEST_POSTGRES_DB", "backend_db")
PRINT_MSG = False


# TODO: For all files read other config file if harrie5-test.conf exists. (Which probably should exists...)
with open("harrie5.conf", "r") as conf:
    config.read_file(conf)


def debug(msg, show: bool):
    if show:
        print(msg)


def backend_db_config(psql):
    """Overwrites the database config to work with the test container"""
    config["database"] = {
        "host": psql.get_container_host_ip(),
        "port": psql.get_exposed_port(psql.port),
        "user": POSTGRES_USER,
        "password": POSTGRES_PASSWORD,
        "database": POSTGRES_DB,
    }


# pylint: disable=redefined-outer-name
@pytest.fixture(scope="session")
def backend_db_connection(backend_db_container):
    conn = psycopg2.connect(
        dbname=backend_db_container.dbname,
        user=backend_db_container.username,
        password=backend_db_container.password,
        port=backend_db_container.get_exposed_port(backend_db_container.port),
        host=backend_db_container.get_container_host_ip(),
    )

    conn.commit()
    yield conn
    conn.close()


@pytest.fixture
def model():
    return Model(str(uuid4()), Queue())


@pytest.fixture(scope="session")
def wait():
    def test_wait(mult=1):
        default_wait = 0.05
        if "test_default_wait" in config["DEFAULT"]:
            default_wait = float(config["DEFAULT"]["test_default_wait"])
        sleep(default_wait * mult)

    return test_wait


@pytest.fixture
def patch_bsn_service(mocker):
    mocker.patch("app.harrie5.plugins.bsn._BSN_SERVICE", BSNOpvragenMock())
    mocker.patch("app.harrie5.plugins.bsn_transform._BSN_SERVICE", BSNOpvragenMock())


# pylint: disable=redefined-outer-name
@pytest.fixture(scope="session", autouse=True)
def backend_db_container():
    debug("\n Creating Postgresql Test database...", PRINT_MSG)
    psql = PostgresContainer(
        "postgres:15-alpine",
        username=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        dbname=POSTGRES_DB,
    )
    debug("\nStarting Postgresql Test database...", PRINT_MSG)
    psql.with_command("postgres -c max_connections=2000 -c listen_addresses='*'")
    psql.start()
    debug(" Running postgresql service on {}".format(psql.get_connection_url()), PRINT_MSG)

    # Wait for PostgreSQL to be ready to accept connections
    max_retries = 60  # Increased from 30 to 60
    retry_count = 0
    connection_ready = False

    while retry_count < max_retries:
        try:
            test_conn = psycopg2.connect(
                dbname=POSTGRES_DB,
                user=POSTGRES_USER,
                password=POSTGRES_PASSWORD,
                port=psql.get_exposed_port(psql.port),
                host=psql.get_container_host_ip(),
                connect_timeout=5,
            )
            # Actually test the connection works
            cursor = test_conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            test_conn.close()
            connection_ready = True
            debug("\nPostgreSQL is ready to accept connections!", PRINT_MSG)
            break
        except (psycopg2.OperationalError, psycopg2.Error) as e:
            debug(f"\nRetry {retry_count + 1}/{max_retries}: {e}", PRINT_MSG)
            retry_count += 1
            sleep(1)

    if not connection_ready:
        raise Exception(f"PostgreSQL container failed to start within {max_retries} seconds")

    config["database"] = {
        "host": psql.get_container_host_ip(),
        "port": psql.get_exposed_port(psql.port),
        "user": POSTGRES_USER,
        "password": POSTGRES_PASSWORD,
        "database": POSTGRES_DB,
    }

    print(f" Running postgresql service on {psql.get_connection_url()}")
    backend_db_config(psql)

    yield psql
    debug("\nStopping Postgresql Test database...", PRINT_MSG)
    psql.stop()


@pytest.fixture()
def clear_vaccinations_table(backend_db_connection):
    cursor = backend_db_connection.cursor()
    cursor.execute("TRUNCATE vaccinations, exported RESTART IDENTITY")
    cursor.close()


@pytest.fixture()
def clear_audits_table(backend_db_connection):
    cursor = backend_db_connection.cursor()
    cursor.execute("TRUNCATE audit_trails; ALTER SEQUENCE public.audit_trails_id_seq RESTART WITH 1;")
    cursor.close()


##
# This way of creating the database is terrible, but it's the only way we can with the current
# container setup.
#
# TODO: Manually create a Postgres container (as we did for harrie4) so we can setup the db properly
##
@pytest.fixture(scope="session")
def backend_db(backend_db_connection):
    backend_db_connection.autocommit = True  # We need to set this to autocommit to create the DB properly
    role_sql = "CREATE USER postgres"
    cursor = backend_db_connection.cursor()
    cursor.execute(role_sql)
    cursor.close()

    with open("tests/itests/backend_db_merged.sql") as sql_file, backend_db_connection.cursor() as cursor:
        sql = ""
        for line in sql_file:
            comment_index = line.find("--")
            block_index = sql.find("$$")
            if comment_index != -1:
                line = line[:comment_index]
            sql = sql + line
            line = line.rstrip()
            if len(line) > 0 and line[-1] == ";":
                if block_index == -1 or (block_index != -1 and sql.find("$$", block_index + 1) != -1):
                    cursor.execute(sql)
                    sql = ""

    test_table = "CREATE TABLE test_data (id SERIAL PRIMARY KEY, data TEXT);"
    cursor = backend_db_connection.cursor()
    cursor.execute(test_table)
    cursor.close()
    backend_db_connection.autocommit = False
    return backend_db_connection


def get_vaccination_batches():
    return [VaccinationBatch(**batch) for batch in mock_vaccinebatches_data]


@pytest.fixture(autouse=True)
def patch_get_vaccination_batches(monkeypatch):
    monkeypatch.setattr(
        "app.harrie5.services.zkvi.vaccinebatchservice.get_vaccination_batches",
        get_vaccination_batches,
    )
