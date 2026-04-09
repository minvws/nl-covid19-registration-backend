# pylint: disable=too-many-lines
import base64
import json
import logging
import os
import queue
import random
import socket
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from os.path import isfile
from threading import Thread
from unittest import skipIf

import psycopg2.extras
import pytest
import requests

from app.harrie5.config import config
from app.harrie5.models.accountjobsyncrequest import AccountJobSyncRequest
from app.harrie5.models.activateadminjob import ActivateAdminJob
from app.harrie5.models.cleaninitialcredentialsjob import CleanInitialCredentialsJob
from app.harrie5.models.createadminjob import CreateAdminJob
from app.harrie5.models.createorganisationjob import CreateOrganisationJob
from app.harrie5.models.deactivateadminjob import DeactivateAdminJob
from app.harrie5.models.resetcredentialsadminjob import ResetCredentialsAdminJob
from app.harrie5.models.updateadminjob import UpdateAdminJob
from app.harrie5.modules.dbreader import DatabaseReader
from app.harrie5.modules.dbwriter import DatabaseUpdateWriter, DatabaseWriter
from app.harrie5.modules.error import ErrorHandler
from app.harrie5.modules.get import SimpleGet
from app.harrie5.modules.post import Post
from app.harrie5.modules.sqlqueuevalidator import SqlQueueValidator
from app.harrie5.streams.administrators import create_threads

from ...utils.regexmatcher import RegexMatcher

config.read("harrie5.conf")


class MockServerRequestHandler(BaseHTTPRequestHandler):
    # pylint: disable=invalid-name
    def do_GET(self):
        account_job_fake_data = {
            "id": str(uuid.uuid4()),
            "created_at": None,
            "email": "testgebruiker@rijksoverheid.nl",
            "user_table": "administrators",
            "job_type": "reset_credentials",
        }

        # Return a response with an HTTP 200 status.
        self.send_response(requests.codes.ok)  # pylint: disable=no-member
        self.send_header("content-type", "application/json")
        self.end_headers()
        resp = ""
        if self.path == "/user/account_jobs":
            resp = json.dumps(account_job_fake_data)

        self.wfile.write(resp.encode("utf-8"))

    # pylint: disable=invalid-name
    def do_POST(self):
        fakedata = {
            "id": "1",
            "name": "Voornaam achternaam",
            "email": "testgebruiker@rijksoverheid.nl",
            "initial_password": "SpraaklerarenMateriaal",
            "otp_url": (
                "otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&issuer=Bananie&algorithm=SHA1&digits=6&period=30"
            ),
        }

        # Return a response with an HTTP 200 status.
        self.send_response(requests.codes.ok)  # pylint: disable=no-member
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        resp = ""
        if self.path == "/user/deactivate" or self.path == "/user/activate":
            resp = json.dumps([])
        if self.path == RegexMatcher("^\\/user|\\/organisation"):
            resp = json.dumps({k: v for k, v in fakedata.items() if k in ("initial_password", "otp_url")})

        self.wfile.write(resp.encode("utf-8"))

    def log_message(self, *args):
        return


def get_free_port():
    sock = socket.socket(socket.AF_INET, type=socket.SOCK_STREAM)  # pylint: disable="no-member"
    sock.bind(("localhost", 0))
    _, port = sock.getsockname()
    sock.close()
    return port


def random_bytes(amount):
    return bytearray(random.getrandbits(8) for i in range(amount))


@pytest.fixture
def encrypt_key_file():
    current_value = config["DEFAULT"]["encrypt_key_file"]
    config["DEFAULT"]["encrypt_key_file"] = "test.key"
    with open("test.key", "w") as test_key:
        test_key.write(base64.b64encode(random_bytes(32)).decode("utf-8"))

    yield
    config["DEFAULT"]["encrypt_key_file"] = current_value
    os.remove("test.key")


@pytest.fixture
def clean_entries(backend_db):
    yield
    with backend_db.cursor() as cursor:
        sql = "DELETE FROM public.administrators"
        cursor.execute(sql)

    with backend_db.cursor() as cursor:
        sql = "DELETE FROM public.account_jobs"
        cursor.execute(sql)


@pytest.fixture
def mock_harrie_4():
    # Configure mock server.
    mock_server_port = get_free_port()
    mock_url = "http://localhost:{}".format(mock_server_port)
    mock_server = HTTPServer(("localhost", mock_server_port), MockServerRequestHandler)
    orig_host = config["DEFAULT"]["harrie4_host"]
    config["DEFAULT"]["harrie4_host"] = mock_url

    # Start running mock server in a separate thread.
    # Daemon threads automatically shut down when the main process exits.
    mock_server_thread = Thread(target=mock_server.serve_forever)
    mock_server_thread.setDaemon(True)
    mock_server_thread.start()
    yield mock_server_thread

    config["DEFAULT"]["harrie4_host"] = orig_host


def create_account_jobs(backend_db, jobs):
    write_columns = [
        "user_id",
        "external_id",
        "fields_data",
        "user_table",
        "response_data",
        "job_type",
        "failed",
        "resolved_at",
        "created_at",
        "email",
    ]

    for account_job in jobs:
        with backend_db.cursor() as cursor:
            sql = "INSERT INTO public.account_jobs " "({}) VALUES ({}) ".format(  # nosec
                ", ".join(write_columns), ", ".join(["%s"] * len(write_columns))
            )

            cursor.execute(sql, account_job)
            backend_db.commit()


def create_administrators(backend_db, admins):
    write_columns = [
        "name",
        "email",
        "initial_password",
        "otp_url",
        "phone",
        "location",
        "street_address",
        "zipcode",
        "city",
        "country",
        "updated_at",
        "created_at",
        "active",
    ]
    out = []
    for admin in admins:
        with backend_db.cursor() as cursor:
            sql = "INSERT INTO public.administrators " "({}) VALUES ({}) RETURNING id;".format(  # nosec
                ", ".join(write_columns), ", ".join(["%s"] * len(write_columns))
            )

            cursor.execute(sql, admin)
            backend_db.commit()
            out.append(cursor.fetchall())

    return out


def clear_account_jobs(backend_db):
    with backend_db.cursor() as cursor:
        sql = "delete from public.account_jobs "
        cursor.execute(sql)
        backend_db.commit()


def clear_organisations(backend_db):
    with backend_db.cursor() as cursor:
        sql = "delete from public.organisations "
        cursor.execute(sql)
        backend_db.commit()


def create_organisation(backend_db, organisations):
    write_columns = ["id", "label", "agb_code", "resolved_at", "status"]

    for organisation in organisations:
        organisation[0] = str(organisation[0])  # Convert the first element (UUID) to a string
        with backend_db.cursor() as cursor:
            sql = "INSERT INTO public.organisations " "({}) VALUES ({}) ".format(  # nosec
                ", ".join(write_columns), ", ".join(["%s"] * len(write_columns))
            )

            cursor.execute(sql, organisation)
            backend_db.commit()


# pylint: disable=redefined-outer-name
# pylint: disable=unused-argument
# pylint: disable=too-many-locals
# pylint: disable=too-many-statements
# pylint: disable=too-many-arguments
# pylint: disable=line-too-long
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_create_admin(backend_db, encrypt_key_file, clean_entries, mock_harrie_4, wait):
    account_jobs = [
        [
            None,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                }
            ),
            "administrators",
            "{}",
            "create",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    create_account_jobs(backend_db, account_jobs)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
    ]

    # First setup the needed queues
    queue_limit = int(config["main"]["queuelimit"])
    # All jobs with errors
    error_queue = queue.Queue()

    # All create admin jobs
    create_admin_jobs = queue.Queue()

    # All account jobs that contain information from the frontend (harrie-4)
    frontend_processed_jobs = queue.Queue(queue_limit)

    # All 'create' account jobs that have been resolved
    create_finalized_jobs = queue.Queue(queue_limit)

    # create_update_id_jobs
    create_update_id_jobs = queue.Queue(queue_limit)

    # Create administrator path
    # Get 'create' account jobs
    DatabaseReader(CreateAdminJob, error_queue, create_admin_jobs)
    wait(1)
    assert not create_admin_jobs.empty()
    assert error_queue.empty()
    create_admin_jobs.put("stop")

    # Create admins in harrie-4
    Post(CreateAdminJob, error_queue, create_admin_jobs, frontend_processed_jobs).run()
    wait(1)
    assert error_queue.empty()

    # Create zeiko administrators
    frontend_processed_jobs.put("stop")
    DatabaseWriter(CreateAdminJob, error_queue, frontend_processed_jobs, create_update_id_jobs).run()
    wait(1)

    assert error_queue.empty()
    create_update_id_jobs.put("stop")
    # Update user_ids on the jobs, so that keiko can find them
    DatabaseWriter(CreateAdminJob, error_queue, create_update_id_jobs, create_finalized_jobs).run()
    wait(1)
    assert error_queue.empty()

    create_finalized_jobs.put("stop")
    DatabaseUpdateWriter(CreateAdminJob, error_queue, create_finalized_jobs, queue.Queue()).run()
    wait(1)
    assert error_queue.empty()
    wait(2)

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking if the user ID is set on the job
        assert first_job.get("user_id") == 1

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None
        assert first_job.get("updated_at") is not None

    # Checking created administrators
    with backend_db.cursor() as cursor:
        sql = "SELECT id, email, initial_password, otp_url FROM public.administrators"

        cursor.execute(sql)
        results = cursor.fetchall()
        first_admin = results[0]

        # Checking if the admin has been created
        assert first_admin[1] == "testgebruiker@rijksoverheid.nl"

        # Initial password
        assert first_admin[2] is not None
        assert first_admin[2].get("ctext") is not None

        # Otp url
        assert first_admin[3] is not None
        assert first_admin[3].get("ctext") is not None


# pylint: disable=redefined-outer-name
# pylint: disable=unused-argument
# pylint: disable=too-many-locals
# pylint: disable=too-many-statements
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_clean_initial_password_admin(backend_db, encrypt_key_file, clean_entries, wait):
    account_jobs = [
        [
            2,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                }
            ),
            "administrators",
            "{}",
            "clean_initial_credentials",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    admins = [
        [
            "test admin",
            "testadmin@rijksoverheid.nl",
            # pylint: disable=protected-access
            CreateAdminJob._encrypt("gezelligwachtwoordentesten"),
            # pylint: disable=protected-access
            CreateAdminJob._encrypt(
                "'otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&issuer=Bananie&algorithm=SHA1&digits=6&period=30'"
            ),
            "0699999999",
            "Locatienaam",
            "Het binnenhof 1",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            # active
            True,
        ]
    ]
    queue_limit = int(config["main"]["queuelimit"])
    create_account_jobs(backend_db, account_jobs)
    create_administrators(backend_db, admins)

    error_queue = queue.Queue()

    # All 'clean initial credentials jobs'
    clean_initial_credentials_jobs = queue.Queue()

    # All 'clean initial credentials' jobs that have been resolved
    clean_finalized_jobs = queue.Queue(queue_limit)

    # Get 'clean credentials' account jobs
    clean_initial_credentials_jobs.put("stop")
    DatabaseReader(CleanInitialCredentialsJob, error_queue, clean_initial_credentials_jobs)
    wait(1)
    assert error_queue.empty()

    # Execute clean credentials jobs
    clean_initial_credentials_jobs.put("stop")
    DatabaseWriter(
        CleanInitialCredentialsJob,
        error_queue,
        clean_initial_credentials_jobs,
        clean_finalized_jobs,
    ).run()
    wait(1)
    assert error_queue.empty()

    # Resolve 'clean' jobs
    clean_finalized_jobs.put("stop")
    DatabaseUpdateWriter(CleanInitialCredentialsJob, error_queue, clean_finalized_jobs).run()
    wait(1)
    assert error_queue.empty()

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
    ]

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking if the user ID is set on the job
        assert first_job.get("user_id") == 2

        # Checking the job type
        assert first_job.get("job_type") == "clean_initial_credentials"

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None
        assert first_job.get("updated_at") is not None

    # Checking created administrators
    with backend_db.cursor() as cursor:
        sql = "SELECT id, email, initial_password, otp_url FROM public.administrators"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_admin = results[0]

        # Checking if the admin has been created
        assert first_admin[1] == "testadmin@rijksoverheid.nl"

        # Checking if the credentials have been cleared
        # Initial password
        assert first_admin[2] is None

        # Otp url
        assert first_admin[3] is None


# pylint: disable=redefined-outer-name
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_update_admin(backend_db, encrypt_key_file, clean_entries, wait):
    account_jobs = [
        [
            3,
            12,
            json.dumps(
                {
                    "name": "Nieuwe naam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Nieuwestraat 999",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                }
            ),
            "administrators",
            "{}",
            "update",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    admins = [
        [
            "test admin",
            "testadminrename@rijksoverheid.nl",
            # pylint: disable=protected-access
            CreateAdminJob._encrypt("gezelligwachtwoordentesten"),
            # pylint: disable=protected-access
            CreateAdminJob._encrypt(
                "'otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&issuer=Bananie&algorithm=SHA1&digits=6&period=30'"
            ),
            "0699999999",
            "Locatienaam",
            "Het binnenhof 1",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            # active
            True,
        ]
    ]
    queue_limit = int(config["main"]["queuelimit"])
    create_account_jobs(backend_db, account_jobs)
    create_administrators(backend_db, admins)

    error_queue = queue.Queue()

    # All 'update details' jobs
    update_admin_jobs = queue.Queue()

    # All 'update details' jobs that have been resolved
    update_finalized_jobs = queue.Queue(queue_limit)

    # Update administrator path
    # Get 'update details' account jobs
    update_admin_jobs.put("stop")
    DatabaseReader(UpdateAdminJob, error_queue, update_admin_jobs)
    wait(1)
    assert error_queue.empty()

    # Execute update details jobs
    update_admin_jobs.put("stop")
    DatabaseWriter(UpdateAdminJob, error_queue, update_admin_jobs, update_finalized_jobs).run()
    wait(1)
    assert error_queue.empty()

    # Resolve 'update details' jobs
    update_finalized_jobs.put("stop")
    DatabaseUpdateWriter(UpdateAdminJob, error_queue, update_finalized_jobs).run()
    wait(1)
    assert error_queue.empty()

    wait(2)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
    ]

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking the job type
        assert first_job.get("job_type") == "update"

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None
        assert first_job.get("updated_at") is not None

    # Checking created administrators
    with backend_db.cursor() as cursor:
        sql = "SELECT id, email, initial_password, otp_url, name, location, street_address FROM public.administrators"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_admin = results[0]

        # Checking if the admin has been updated
        assert first_admin[1] == "testgebruiker@rijksoverheid.nl"

        # Initial password
        assert first_admin[2] is not None

        # Otp url
        assert first_admin[3] is not None

        # Name
        assert first_admin[4] == "Nieuwe naam"

        # Street name
        assert first_admin[6] == "Nieuwestraat 999"


# pylint: disable=redefined-outer-name
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_deactivate_admin(backend_db, encrypt_key_file, clean_entries, caplog, wait, mock_harrie_4):
    admins = [
        [
            "test admin",
            "testgebruiker-deactive-test@rijksoverheid.nl",
            # pylint: disable=protected-access
            CreateAdminJob._encrypt("gezelligwachtwoordentesten"),
            # pylint: disable=protected-access
            CreateAdminJob._encrypt(
                "'otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&issuer=Bananie&algorithm=SHA1&digits=6&period=30'"
            ),
            "0699999999",
            "Locatienaam",
            "Het binnenhof 1",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            True,
        ]
    ]
    queue_limit = int(config["main"]["queuelimit"])
    admin_ids = create_administrators(backend_db, admins)
    account_jobs = [
        [
            admin_ids[0][0],
            12,
            json.dumps({}),
            "administrators",
            "{}",
            "deactivate",
            False,
            None,
            None,
            "testgebruiker-deactive-test@rijksoverheid.nl",
        ]
    ]
    create_account_jobs(backend_db, account_jobs)
    error_queue = queue.Queue()

    deactivate_admin_jobs = queue.Queue()
    frontend_deactivate_admin_jobs = queue.Queue(queue_limit)
    resolved_deactivate_admin_jobs = queue.Queue(queue_limit)

    thread = DatabaseReader(DeactivateAdminJob, error_queue, deactivate_admin_jobs)
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not deactivate_admin_jobs.empty()

    thread = Post(
        DeactivateAdminJob,
        error_queue,
        deactivate_admin_jobs,
        frontend_deactivate_admin_jobs,
    )
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not frontend_deactivate_admin_jobs.empty()

    thread = DatabaseWriter(
        DeactivateAdminJob,
        error_queue,
        frontend_deactivate_admin_jobs,
        resolved_deactivate_admin_jobs,
    )
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not resolved_deactivate_admin_jobs.empty()

    thread = DatabaseUpdateWriter(DeactivateAdminJob, error_queue, resolved_deactivate_admin_jobs)
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not resolved_deactivate_admin_jobs.empty()

    wait(2)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
    ]

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking the job type
        assert first_job.get("job_type") == "deactivate"

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None
        assert first_job.get("updated_at") is not None

    # Checking created administrators
    with backend_db.cursor() as cursor:
        sql = "SELECT id, active, email FROM public.administrators"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_admin = results[0]

        assert first_admin[2] == "testgebruiker-deactive-test@rijksoverheid.nl"
        # admin should be inactive now
        assert not first_admin[1]


# pylint: disable=redefined-outer-name
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_activate_admin(backend_db, encrypt_key_file, clean_entries, caplog, wait, mock_harrie_4):
    admins = [
        [
            "test admin",
            "testgebruiker-activate-test@rijksoverheid.nl",
            # pylint: disable=protected-access
            CreateAdminJob._encrypt("gezelligwachtwoordentesten"),
            # pylint: disable=protected-access
            CreateAdminJob._encrypt(
                "'otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&issuer=Bananie&algorithm=SHA1&digits=6&period=30'"
            ),
            "0699999999",
            "Locatienaam",
            "Het binnenhof 1",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            # active
            False,
        ]
    ]
    queue_limit = int(config["main"]["queuelimit"])
    admin_ids = create_administrators(backend_db, admins)
    account_jobs = [
        [
            admin_ids[0][0],
            12,
            json.dumps({}),
            "administrators",
            "{}",
            "activate",
            False,
            None,
            None,
            "testgebruiker-activate-test@rijksoverheid.nl",
        ]
    ]
    create_account_jobs(backend_db, account_jobs)
    error_queue = queue.Queue()

    activate_admin_jobs = queue.Queue()
    frontend_activate_admin_jobs = queue.Queue(queue_limit)
    resolved_activate_admin_jobs = queue.Queue(queue_limit)

    thread = DatabaseReader(ActivateAdminJob, error_queue, activate_admin_jobs)
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not activate_admin_jobs.empty()

    thread = Post(ActivateAdminJob, error_queue, activate_admin_jobs, frontend_activate_admin_jobs)
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not frontend_activate_admin_jobs.empty()

    thread = DatabaseWriter(
        ActivateAdminJob,
        error_queue,
        frontend_activate_admin_jobs,
        resolved_activate_admin_jobs,
    )
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not resolved_activate_admin_jobs.empty()

    thread = DatabaseUpdateWriter(ActivateAdminJob, error_queue, resolved_activate_admin_jobs)
    wait(2)
    thread.stop()
    assert error_queue.empty()
    assert not resolved_activate_admin_jobs.empty()

    wait(2)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
    ]

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking the job type
        assert first_job.get("job_type") == "activate"

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None
        assert first_job.get("updated_at") is not None

    # Checking created administrators
    with backend_db.cursor() as cursor:
        sql = "SELECT id, active, email FROM public.administrators"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_admin = results[0]

        assert first_admin[2] == "testgebruiker-activate-test@rijksoverheid.nl"
        # admin should be active now
        assert first_admin[1]


# pylint: disable=redefined-outer-name
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_reset_credentials(backend_db, encrypt_key_file, clean_entries, mock_harrie_4, wait, caplog):
    caplog.set_level(logging.DEBUG)
    admins = [
        [
            "test admin",
            "testgebruiker@rijksoverheid.nl",
            None,
            None,
            "0699999999",
            "Locatienaam",
            "Nieuwestraat 999",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            # active
            True,
        ]
    ]
    queue_limit = int(config["main"]["queuelimit"])
    admin_ids = create_administrators(backend_db, admins)
    account_jobs = [
        [
            admin_ids[0][0],
            55,
            json.dumps(
                {
                    "name": "Nieuwe naam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Nieuwestraat 999",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                }
            ),
            "administrators",
            "{}",
            "reset_credentials",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]
    create_account_jobs(backend_db, account_jobs)

    error_queue = queue.Queue()
    reset_credentials_jobs = queue.Queue()
    reset_frontend_processed_jobs = queue.Queue(queue_limit)
    reset_written_jobs = queue.Queue(queue_limit)

    thread = DatabaseReader(ResetCredentialsAdminJob, error_queue, reset_credentials_jobs)
    wait(2)
    assert error_queue.empty()
    thread.stop()

    thread = Post(
        ResetCredentialsAdminJob,
        error_queue,
        reset_credentials_jobs,
        reset_frontend_processed_jobs,
    )
    wait(2)
    assert error_queue.empty()
    thread.stop()

    thread = DatabaseWriter(
        ResetCredentialsAdminJob,
        error_queue,
        reset_frontend_processed_jobs,
        reset_written_jobs,
    )
    wait(2)
    assert error_queue.empty()
    thread.stop()

    thread = DatabaseUpdateWriter(ResetCredentialsAdminJob, error_queue, reset_written_jobs)
    wait(2)
    assert error_queue.empty()
    thread.stop()

    wait(2)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
    ]

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking the job type
        assert first_job.get("job_type") == "reset_credentials"

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None
        assert first_job.get("updated_at") is not None

    # Checking created administrators
    with backend_db.cursor() as cursor:
        sql = "SELECT initial_password, otp_url FROM public.administrators"

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_admin = results[0]

        # Initial password
        assert first_admin[0] is not None
        assert first_admin[0].get("ctext") is not None

        # Otp url
        assert first_admin[1] is not None
        assert first_admin[1].get("ctext") is not None


# pylint: disable=redefined-outer-name
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_sync_account_jobs(mock_harrie_4, backend_db, encrypt_key_file, clean_entries, wait, caplog):
    caplog.set_level(logging.DEBUG)
    admins = [
        [
            "test admin",
            "testgebruiker@rijksoverheid.nl",
            None,
            None,
            "0699999999",
            "Locatienaam",
            "Nieuwestraat 999",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            # active
            True,
        ]
    ]
    queue_limit = int(config["main"]["queuelimit"])
    admin_ids = create_administrators(backend_db, admins)

    # Syncing account jobs from frontend_db to backend_db
    unsynced_account_jobs = queue.Queue()
    written_account_jobs = queue.Queue(queue_limit)
    error_queue = queue.Queue()

    # Sync frontend account jobs
    thread = SimpleGet(AccountJobSyncRequest, error_queue, unsynced_account_jobs)
    thread.wake()
    wait()
    assert thread.is_alive()
    assert error_queue.empty()
    assert not unsynced_account_jobs.empty()
    thread.stop()

    thread = DatabaseWriter(AccountJobSyncRequest, error_queue, unsynced_account_jobs, written_account_jobs)
    wait(2)
    assert error_queue.empty()
    assert not written_account_jobs.empty()
    thread.stop()

    thread = Post(AccountJobSyncRequest, error_queue, written_account_jobs)
    wait(2)
    if not error_queue.empty():
        error = error_queue.get()
        print(error.exception)
    assert error_queue.empty()
    thread.stop()
    table_columns = [
        "id",
        "user_id",
        "fields_data",
        "user_table",
        "response_data",
        "job_type",
        "failed",
        "resolved_at",
        "created_at",
        "updated_at",
        "email",
    ]

    # Checking updated account jobs
    # Note: Worker should write to 'account_job_requests' not 'account_jobs' because these requests are coming from frontend
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_job_requests".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]

        # Checking the job type
        assert first_job.get("job_type") == "reset_credentials"

        # It should point to the correct admin user
        assert first_job.get("user_id") == admin_ids[0][0][0]
        assert first_job.get("user_table") == "administrators"
        assert first_job.get("fields_data") == {"email": "testgebruiker@rijksoverheid.nl"}

        # The account_job_request will be resolved by keiko
        assert first_job.get("resolved_at") is None
        assert first_job.get("created_at") is not None


# pylint: disable=redefined-outer-name
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_set_failed_harrie4_admin(backend_db, clean_entries, wait):
    orig_host = config["DEFAULT"]["harrie4_host"]
    config["DEFAULT"]["harrie4_host"] = "https://localhost/this-should-fail-harrie-4"
    account_jobs = [
        [
            None,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                }
            ),
            "administrators",
            "{}",
            "create",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    create_account_jobs(backend_db, account_jobs)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "response_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
        "failed",
    ]

    # First setup the needed queues
    queue_limit = int(config["main"]["queuelimit"])
    # All jobs with errors
    error_queue = queue.Queue()

    # All create admin jobs
    create_admin_jobs = queue.Queue()

    # All account jobs that contain information from the frontend (harrie-4)
    frontend_processed_jobs = queue.Queue(queue_limit)

    # Create administrator path
    # Get 'create' account jobs
    DatabaseReader(CreateAdminJob, error_queue, create_admin_jobs)
    wait(1)
    assert not create_admin_jobs.empty()
    assert error_queue.empty()
    create_admin_jobs.put("stop")

    # Create admins in harrie-4
    Post(CreateAdminJob, error_queue, create_admin_jobs, frontend_processed_jobs).run()
    wait(2)
    assert not error_queue.empty()

    ErrorHandler(error_queue)
    wait(2)

    assert error_queue.empty()

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]
        assert first_job["response_data"].get("frontend_db") == "Failed to connect to harrie-4"
        assert first_job["response_data"].get("backend_db") is None

        # Checking the job type
        assert first_job.get("failed")

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None

    config["DEFAULT"]["harrie4_host"] = orig_host


# pylint: disable=redefined-outer-name too-many-arguments line-too-long
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_failed_backend_db_create_admin(backend_db, encrypt_key_file, clean_entries, mock_harrie_4, wait):
    account_jobs = [
        [
            None,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testadmin@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                }
            ),
            "administrators",
            "{}",
            "create",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    admins = [
        [
            "test admin",
            "testadmin@rijksoverheid.nl",
            # pylint: disable=protected-access
            CreateAdminJob._encrypt("gezelligwachtwoordentesten"),
            # pylint: disable=protected-access
            CreateAdminJob._encrypt(
                "'otpauth://totp/Bananie:kees?secret=ZOVP2L5OV4CKH4ZL&issuer=Bananie&algorithm=SHA1&digits=6&period=30'"
            ),
            "0699999999",
            "Locatienaam",
            "Het binnenhof 1",
            "1111AA",
            "Den Haag",
            "Nederland",
            datetime.now(),
            datetime.now(),
            True,
        ]
    ]

    create_account_jobs(backend_db, account_jobs)
    create_administrators(backend_db, admins)

    table_columns = [
        "id",
        "user_id",
        "external_id",
        "fields_data",
        "response_data",
        "created_at",
        "updated_at",
        "resolved_at",
        "user_table",
        "job_type",
        "failed",
    ]

    # First setup the needed queues
    queue_limit = int(config["main"]["queuelimit"])
    # All jobs with errors
    error_queue = queue.Queue()

    # All create admin jobs
    create_admin_jobs = queue.Queue()

    # All account jobs that contain information from the frontend (harrie-4)
    frontend_processed_jobs = queue.Queue(queue_limit)

    # create_update_id_jobs
    create_update_id_jobs = queue.Queue(queue_limit)

    # Create administrator path
    # Get 'create' account jobs
    DatabaseReader(CreateAdminJob, error_queue, create_admin_jobs)
    wait(1)
    assert not create_admin_jobs.empty()
    assert error_queue.empty()
    create_admin_jobs.put("stop")

    # Create admins in harrie-4
    Post(CreateAdminJob, error_queue, create_admin_jobs, frontend_processed_jobs).run()
    wait(1)
    assert error_queue.empty()

    # Create zeiko administrators
    frontend_processed_jobs.put("stop")
    DatabaseWriter(CreateAdminJob, error_queue, frontend_processed_jobs, create_update_id_jobs).run()
    wait(1)
    assert not error_queue.empty()

    ErrorHandler(error_queue)
    wait(2)

    # Checking updated account jobs
    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT {} FROM public.account_jobs".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        first_job = results[0]
        assert first_job["response_data"].get("frontend_db") is None
        assert first_job["response_data"].get("backend_db") == "Exception writing to database"

        # Checking the job type
        assert first_job.get("failed")

        # Checking if the job is marked as resolved
        assert first_job.get("resolved_at") is not None


# pylint: disable=redefined-outer-name too-many-arguments line-too-long
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
def test_create_organisation(backend_db, mock_harrie_4, wait):
    # create organisation in backend_db
    organisations = [[uuid.uuid4(), "test locatie", "12345678", None, "created"]]
    create_organisation(backend_db, organisations)

    queue_limit = int(config["main"]["queuelimit"])
    error_queue = queue.Queue()

    unsynched_organisation_jobs = queue.Queue()
    frontend_synced_organisation_jobs = queue.Queue(queue_limit)

    # Organisations
    # Read unsynchronized organisations from database
    DatabaseReader(CreateOrganisationJob, error_queue, unsynched_organisation_jobs)
    wait(1)
    assert not unsynched_organisation_jobs.empty()
    assert error_queue.empty()
    unsynched_organisation_jobs.put("stop")

    # Synchronize organisations with harrie-4 / frontend
    Post(
        CreateOrganisationJob,
        error_queue,
        unsynched_organisation_jobs,
        frontend_synced_organisation_jobs,
    )
    wait(1)
    assert not frontend_synced_organisation_jobs.empty()
    assert error_queue.empty()
    unsynched_organisation_jobs.put("stop")

    # Set synchronized organisations in database
    DatabaseUpdateWriter(CreateOrganisationJob, error_queue, frontend_synced_organisation_jobs)
    wait(1)
    assert frontend_synced_organisation_jobs.empty()
    assert error_queue.empty()

    table_columns = ["id", "label", "agb_code", "resolved_at"]
    with backend_db.cursor() as cursor:
        sql = "SELECT {} FROM public.organisations".format(", ".join(table_columns))

        cursor.execute(sql)
        results = cursor.fetchall()
        assert len(results) == 1
        # Checking if the organisation is marked as resolved
        resolved_at = results[0][3]
        assert resolved_at is not None
        assert isinstance(resolved_at, datetime)


@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_create_administrator_should_not_create_when_org_isnt_created(backend_db, mock_harrie_4, wait):
    organisation_id = str(uuid.uuid4())
    # create organisation in backend_db
    organisations = [[organisation_id, "test locatie", "12345678", None, "created"]]
    account_jobs = [
        [
            None,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                    "organisation": organisation_id,
                }
            ),
            "administrators",
            "{}",
            "create",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    create_organisation(backend_db, organisations)
    create_account_jobs(backend_db, account_jobs)

    sql_queue_validator_input_queue = queue.Queue()
    output_queue = queue.Queue()
    error_queue = queue.Queue()

    DatabaseReader(CreateAdminJob, error_queue, sql_queue_validator_input_queue)
    SqlQueueValidator(CreateAdminJob, sql_queue_validator_input_queue, output_queue, error_queue)

    wait(5)

    assert output_queue.empty()
    assert error_queue.empty()


# pylint: disable=redefined-outer-name too-many-arguments line-too-long
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_create_administrator_should_create_when_org_is_created(backend_db, mock_harrie_4, wait):
    organisation_id = str(uuid.uuid4())
    # create organisation in backend_db
    organisations = [[organisation_id, "test locatie", "12345678", datetime.now(), "created"]]
    account_jobs = [
        [
            None,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                    "organisation": organisation_id,
                }
            ),
            "administrators",
            "{}",
            "create",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    create_organisation(backend_db, organisations)
    create_account_jobs(backend_db, account_jobs)

    sql_queue_validator_input_queue = queue.Queue()
    output_queue = queue.Queue()
    error_queue = queue.Queue()

    DatabaseReader(CreateAdminJob, error_queue, sql_queue_validator_input_queue)
    SqlQueueValidator(CreateAdminJob, sql_queue_validator_input_queue, output_queue, error_queue)

    wait(5)

    assert error_queue.empty()
    assert not output_queue.empty()


# pylint: disable=redefined-outer-name too-many-arguments line-too-long
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_create_organisation_after_creating_administrator(backend_db, mock_harrie_4, clean_entries, wait):
    clear_organisations(backend_db)
    clear_account_jobs(backend_db)

    organisation_id = str(uuid.uuid4())

    organisations = [[organisation_id, "test locatie", "12345678", None, "created"]]
    account_jobs = [
        [
            None,
            12,
            json.dumps(
                {
                    "name": "Voornaam achternaam",
                    "email": "testgebruiker@rijksoverheid.nl",
                    "phone": "0699999999",
                    "location": "Locatienaam",
                    "street_address": "Teststraat 1",
                    "city": "Den Haag",
                    "country": "Nederland",
                    "zipcode": "1111AA",
                    "organisation": organisation_id,
                }
            ),
            "administrators",
            "{}",
            "create",
            False,
            None,
            None,
            "testgebruiker@rijksoverheid.nl",
        ]
    ]

    threads = create_threads()
    wait()

    database_reader_create_admin_job = threads[0]
    database_reader_create_org_job = threads[16]
    post_create_admin_job = threads[2]
    post_create_org_job = threads[17]

    assert post_create_admin_job.in_queue.empty()
    assert post_create_admin_job.error_queue.empty()

    assert database_reader_create_admin_job.name == "DatabaseReader"
    assert database_reader_create_admin_job.cls.__name__ == "CreateAdminJob"
    assert database_reader_create_org_job.name == "DatabaseReader"
    assert database_reader_create_org_job.cls.__name__ == "CreateOrganisationJob"
    assert post_create_admin_job.name == "Post"
    assert post_create_admin_job.cls.__name__ == "CreateAdminJob"
    assert post_create_org_job.name == "Post"
    assert post_create_org_job.cls.__name__ == "CreateOrganisationJob"

    post_create_admin_job.stop()
    post_create_org_job.stop()

    wait()

    assert post_create_admin_job.in_queue.empty()
    assert post_create_org_job.in_queue.empty()

    create_organisation(backend_db, organisations)
    create_account_jobs(backend_db, account_jobs)

    database_reader_create_admin_job.run()

    wait(5)

    assert post_create_admin_job.in_queue.empty()

    with backend_db.cursor() as cursor:
        sql = "update public.organisations " "set resolved_at = '{}'".format(datetime.now())  # nosec
        cursor.execute(sql)
        backend_db.commit()

    wait()

    database_reader_create_admin_job.run()

    wait(5)

    assert post_create_admin_job.error_queue.empty()
    assert not post_create_admin_job.in_queue.empty()


# pylint: disable=redefined-outer-name too-many-arguments line-too-long
@skipIf(not isfile(config.get("DEFAULT", "harrie4_cert")), "cannot find harrie4 certificate")
@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning::")
def test_update_organisation(backend_db, mock_harrie_4, wait, clean_entries):
    clear_organisations(backend_db)
    clear_account_jobs(backend_db)

    organisation_id = str(uuid.uuid4())

    organisations = [[organisation_id, "test locatie", "12345678", datetime.now(), "updated"]]

    threads = create_threads()
    wait()

    database_reader_update_org_job = threads[19]
    post_update_org_job = threads[20]
    database_writer_update_org_job = threads[21]

    assert post_update_org_job.in_queue.empty()
    assert post_update_org_job.error_queue.empty()

    assert database_reader_update_org_job.name == "DatabaseReader"
    assert database_reader_update_org_job.cls.__name__ == "UpdateOrganisationJob"

    assert post_update_org_job.name == "Post"
    assert post_update_org_job.cls.__name__ == "UpdateOrganisationJob"

    assert database_writer_update_org_job.name == "DatabaseUpdateWriter"
    assert database_writer_update_org_job.cls.__name__ == "UpdateOrganisationJob"

    post_update_org_job.stop()
    database_writer_update_org_job.stop()

    wait()

    assert post_update_org_job.in_queue.empty()

    create_organisation(backend_db, organisations)

    database_reader_update_org_job.run()

    assert post_update_org_job.error_queue.empty()
    assert not post_update_org_job.in_queue.empty()

    message = post_update_org_job.in_queue.get(timeout=1)
    post_update_org_job.process(message)
    post_update_org_job.put_on_out_queue(message)

    assert post_update_org_job.error_queue.empty()
    assert post_update_org_job.in_queue.empty()
    assert not database_writer_update_org_job.in_queue.empty()

    message = database_writer_update_org_job.in_queue.get(timeout=1)
    database_writer_update_org_job.process(message)

    assert post_update_org_job.error_queue.empty()
    assert post_update_org_job.in_queue.empty()
    assert database_writer_update_org_job.in_queue.empty()

    with backend_db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
        sql = "SELECT * FROM public.organisations WHERE id = %s and status = %s"

        cursor.execute(sql, [organisation_id, "ready"])
        results = cursor.fetchall()

        assert len(results) == 1
        updated_organisation = results[0]

        assert updated_organisation.get("resolved_at") is not None
        assert updated_organisation.get("updated_at") is not None
