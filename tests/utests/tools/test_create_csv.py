from subprocess import PIPE, Popen  # nosec
from datetime import datetime
from tempfile import NamedTemporaryFile

import json
import pytest
import pytz
import psycopg2

from app.harrie5.config import config
from app.harrie5.services.zkvi.vaccinebatchservice import VaccinationBatchService
from tools import create_csv as dut
from ...mock_classes.nacl import MockBox
from ...mock_classes.plugins import MockPlugins, MockTransformer


def decrypt(data, keyfile):
    process = Popen(
        [config['DEFAULT']['openssl_bin'], 'cms', '-decrypt', '-aes-256-cbc', '-inform', 'pem', '-inkey', keyfile],
        stdout=PIPE,
        stdin=PIPE,
        stderr=PIPE,
    )
    process.communicate(input=data.encode('utf-8'))
    process.stdin.close()  # End of input
    process.wait()  # Wait for process to end
    output = process.communicate()  # Read encrypted data from stdout of the openssl process
    error = output[1].decode('utf-8')
    if len(error) > 0:
        raise Exception("OpenSSL returned an error", error)
    if process.returncode != 0:
        raise Exception("OpenSSL returned a non zero return code", process.returncode)
    decrypted_data = output[0].decode('utf-8')
    return decrypted_data


# pylint: disable=R0903:
class MockBSNOpvragenService:
    def __init__(self):
        pass

    def request(self, _):
        return {"Geboortedatum": type('obj', (object,), {"Werkelijk": "19700101"})}


class MockPostcode2Service:
    def __init__(self):
        pass


def clear_tables(backend_db):
    with backend_db.cursor() as curr:
        curr.execute('DELETE FROM exported; DELETE FROM vaccinations; DELETE FROM vaccinations;')
    backend_db.commit()


def read_exported_table(backend_db):
    sql = "SELECT * FROM exported;"
    with backend_db.cursor(cursor_factory=psycopg2.extras.DictCursor) as curr:
        curr.execute(sql)
        return curr.fetchall()


def read_audit_table(backend_db):
    sql = "SELECT user_email, request, event_code, action_code, allowed_admin_view, id, failed FROM audit_trails;"
    with backend_db.cursor(cursor_factory=psycopg2.extras.DictCursor) as curr:
        curr.execute(sql)
        return curr.fetchall()


def read_vaccinations_table_cims_id(backend_db):
    sql = "SELECT cims_id FROM vaccinations;"
    with backend_db.cursor(cursor_factory=psycopg2.extras.DictCursor) as curr:
        curr.execute(sql)
        return curr.fetchall()


def insert_vaccinations(backend_db, identification='bsn'):
    sql = (
        "INSERT INTO vaccinations (external_id, lot_number, agb_code, payload, year_of_birth, selection_criterion,"
        " first_vaccination, second_vaccination, additional_vaccination, vaccination_number,"
        " type_of_identification, vaccine_name, applicator, vaccination_location_postal_code_digits, orig_message,"
        " validated, booster) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);"
    )
    value_maps = [
        [
            # First Vaccination
            "de32bf95-026b-4a7e-b546-c65367c7f24b",  # external_id
            "EJ6795",  # lot_number
            "123456789",  # agb_code
            json.dumps(
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-02-01",
                            "bsn": "123456789",
                            "surname": "de Vries",
                            "date_of_birth": "2021",
                            "location": "Duckstad",
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk=",
                }
            ),
            2021,  # year_of_birth
            1,  # selection_criterion
            datetime.strptime("2021-02-01", "%Y-%m-%d").date(),  # first_vaccination
            None,  # second_vaccination
            None,  # additional vaccination
            1,  # vaccination number
            "bsn",  # type_of_identification
            "COVID - 19 VACCIN PFIZER INJVLST 0, 3ML",  # vaccine_name
            "Testerson",  # applicator
            0,  # vaccination_location_postal_code_digits,
            json.dumps({}),  # orig_message
            True,  # validated
            None,  # booster
        ],
        [
            # Second Vaccination
            "de32bf95-026b-4a7e-b546-c65367c7f25b",  # external_id
            "EJ6796",  # lot_number
            "987654321",  # agb_code
            json.dumps(
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-12",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael",
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk=",
                }
            ),
            2021,  # year_of_birth
            2,  # selection_criterion
            None,  # first_vaccination
            datetime.strptime("2021-01-12", "%Y-%m-%d").date(),  # second_vaccination
            None,  # additional vaccination
            2,  # vaccination_number
            identification,  # type_of_identification
            "COVID - 19 VACCIN PFIZER INJVLST 0, 3ML",  # vaccine_name
            "Testerson",  # applicator
            0,  # vaccination_location_postal_code_digits,
            json.dumps({}),  # orig_message,
            True,  # validated
            None,  # booster
        ],
        [
            # Additional vaccination (vaccination number 3 or more)
            "de32bf95-026b-4a7e-b546-c65367c7f26b",  # external_id
            "EM0477",  # lot_number
            "987654321",  # agb_code
            json.dumps(
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-12",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael",
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk=",
                }
            ),
            2021,  # year_of_birth
            2,  # selection_criterion
            None,  # first_vaccination
            None,  # second_vaccination
            datetime.strptime("2021-01-12", "%Y-%m-%d").date(),  # additional vaccination
            3,  # vaccination_number
            identification,  # type_of_identification
            "COVID - 19 VACCIN PFIZER INJVLST 0, 3ML",  # vaccine_name
            "Testerson",  # applicator
            0,  # vaccination_location_postal_code_digits,
            json.dumps({}),  # orig_message,
            True,  # validated
            None,  # booster
        ],
        [
            # Additional vaccination with booster
            "de32bf95-026b-4a7e-b546-c65367c7f27b",  # external_id
            "EJ6134",  # lot_number
            "987654321",  # agb_code
            json.dumps(
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-18",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael",
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk=",
                }
            ),
            2021,  # year_of_birth
            2,  # selection_criterion
            None,  # first_vaccination
            None,  # second_vaccination
            datetime.strptime("2021-01-18", "%Y-%m-%d").date(),  # additional vaccination
            1,  # with booster
            identification,  # type_of_identification
            "COVID - 19 VACCIN PFIZER INJVLST 0, 3ML",  # vaccine_name
            "Testerson",  # applicator
            0,  # vaccination_location_postal_code_digits,
            json.dumps({}),  # orig_message,
            True,  # validated
            1,  # booster
        ],
        [
            # Additional vaccination with second booster
            "de32bf95-026b-4a7e-b546-c65367c7f28b",  # external_id
            "300042698",  # lot_number
            "987654321",  # agb_code
            json.dumps(
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-18",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "1971-12-31",
                            "location": "Zonnedael",
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk=",
                }
            ),
            2021,  # year_of_birth
            2,  # selection_criterion
            None,  # first_vaccination
            None,  # second_vaccination
            datetime.strptime("2021-01-18", "%Y-%m-%d").date(),  # additional vaccination
            None,  # vaccination_number
            identification,  # type_of_identification
            "COVID - 19 VACCIN PFIZER INJVLST 0, 3ML",  # vaccine_name
            "Testerson",  # applicator
            0,  # vaccination_location_postal_code_digits,
            json.dumps({}),  # orig_message,
            True,  # validated
            2,  # booster
        ],
        [
            # Broken vaccination entry:
            "de32bf95-026b-4a7e-b546-c65367c7f29b",  # external_id
            "EJ6788",  # lot_number
            "987654321",  # agb_code
            json.dumps(
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-18",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael",
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk=",
                }
            ),
            2021,  # year_of_birth
            2,  # selection_criterion
            None,  # first_vaccination
            None,  # second_vaccination
            None,  # additional vaccination
            0,  # vaccination_number
            identification,  # type_of_identification
            "COVID - 19 VACCIN PFIZER INJVLST 0, 3ML",  # vaccine_name
            "Testerson",  # applicator
            0,  # vaccination_location_postal_code_digits,
            json.dumps({}),  # orig_message,
            True,  # validated
            None,  # booster
        ],
    ]

    with backend_db.cursor(cursor_factory=psycopg2.extras.DictCursor) as curr:
        for value_map in value_maps:
            curr.execute(sql, value_map)
        backend_db.commit()


@pytest.fixture
def exporter():  # pylint: disable=redefined-outer-name
    dut.plugins = MockPlugins({'bsn_transform': MockTransformer({"date_of_birth": "1970-01-01"})})
    mock_box = MockBox()
    mock_bsn = MockBSNOpvragenService()
    vaccination_batch_collection = VaccinationBatchService()
    mock_postcode = MockPostcode2Service()

    return dut.Exporter(
        mock_box,
        datetime.strptime("2020-01-01", "%Y-%m-%d").date(),
        mock_bsn,
        vaccination_batch_collection,
        mock_postcode,
    )


@pytest.fixture
def cert_file():
    cert = b"""-----BEGIN CERTIFICATE-----
MIIDazCCAlOgAwIBAgIUXYj9H92MeouXbH5rFxbQK8jvXgUwDQYJKoZIhvcNAQEL
BQAwRTELMAkGA1UEBhMCQVUxEzARBgNVBAgMClNvbWUtU3RhdGUxITAfBgNVBAoM
GEludGVybmV0IFdpZGdpdHMgUHR5IEx0ZDAeFw0yMTAyMTMxNTA3MzVaFw0yMTAz
MTUxNTA3MzVaMEUxCzAJBgNVBAYTAkFVMRMwEQYDVQQIDApTb21lLVN0YXRlMSEw
HwYDVQQKDBhJbnRlcm5ldCBXaWRnaXRzIFB0eSBMdGQwggEiMA0GCSqGSIb3DQEB
AQUAA4IBDwAwggEKAoIBAQD2Ugv5l9uDndw5zqdruka0AFPr1xhyDHWrGvegTyLq
te8IV0MWCNHM64uv6Wxynrm+MTjvlnXj9MUxc99YABt+lJo8QNEABzBaw64qTKAs
MjlS/EgXmyH1ynwg38B4b361g4MnvZlkH8cxojtUJ3ocjFr+lxS99U3TUEUyG1Ad
HyzLHm65Zgm7Iea9mB/0RAcH+cJ3jkdx+cUtSZmPnnD7pwC89NAuzf9uzU5VwM3u
9Qs/3py4lRAYR0GQKwf8R8HLWCCBYVQgFD4+Lvn7Icq96Zbmfb8uyxsGIEJfOLCY
YCGy/8zjrQudLRF55Pso0iN3DQ020sbw3Dm/k1hfR5v3AgMBAAGjUzBRMB0GA1Ud
DgQWBBTCMcMO3gt3lMfQMxt+TG4e1sFV8DAfBgNVHSMEGDAWgBTCMcMO3gt3lMfQ
Mxt+TG4e1sFV8DAPBgNVHRMBAf8EBTADAQH/MA0GCSqGSIb3DQEBCwUAA4IBAQA9
Gshov9iCk1dZ/OfK8JUe0+dwVs4DWp5TxsYvCbdCaLqnB7vZdCHao9aWd+um33dM
XuVj1kTHtpN2o3XxtVDx5NEzPvxTHZvjXkJ7TM9S7nDzIyScRJI1e8n0U2Q6PmNp
dQKDu8xL81vuERVqnxQgmTHUy5z1nw2oBMANjOD9gHhR5MOAY3pvoDGn3uWYxhcD
BdtlVy4YMJPrzU3czzsr7eR9xaZ9BCrySYHJH1Z2kE5Zs19+62kTRBhDK/P7hxDo
zMOZVptIw4693bNaq+sQaQx5O5hwb/x1ejTAXN/NCeSvnJ8K2oxXtuVcBIkBh4ky
I66iS+x5C5hD4TGF3kGd
-----END CERTIFICATE-----"""

    c_file = NamedTemporaryFile(delete=False)
    c_file.write(cert)
    c_file.flush()

    return c_file


@pytest.fixture
def key_file():
    key = b"""-----BEGIN RSA PRIVATE KEY-----
MIIEowIBAAKCAQEA9lIL+Zfbg53cOc6na7pGtABT69cYcgx1qxr3oE8i6rXvCFdD
FgjRzOuLr+lscp65vjE475Z14/TFMXPfWAAbfpSaPEDRAAcwWsOuKkygLDI5UvxI
F5sh9cp8IN/AeG9+tYODJ72ZZB/HMaI7VCd6HIxa/pcUvfVN01BFMhtQHR8syx5u
uWYJuyHmvZgf9EQHB/nCd45HcfnFLUmZj55w+6cAvPTQLs3/bs1OVcDN7vULP96c
uJUQGEdBkCsH/EfBy1gggWFUIBQ+Pi75+yHKvemW5n2/LssbBiBCXziwmGAhsv/M
460LnS0ReeT7KNIjdw0NNtLG8Nw5v5NYX0eb9wIDAQABAoIBAFE+XpTEcbLHroui
jbYKiqd0NDnliDqVwXneOy60619fAqhNn+L0pb5hMoGjDBICKGGC+rSLe/bkFOZq
wY/U+TyW5whYmJbZyCknwZpSC8KIDkBA1cZzdJANaUOuiV0v6SsVZX0GHEHZ+Wl1
iPwIyU4BPUIbssu0zSaVoz0TpSj1Kbo1la9IxHSSnM/Z1zMwIrqRyoBRI6HR/8Po
n7KOp6+XokXIuo2Egnubh9ETFG7xiEKA/uI0GG+PMw5eRm6qR2NlMApTs5FQUl5I
6DFCHmZEkIQ75xFNVl1BVDhJ6sh3vDVu9GrL/4Cev0zuqwDNRdC/FXhIu5HAcQwR
jJ+H0QECgYEA+4riqLPbGPoM72mJWBe3SdJt7I8GD93ZEq3H45qP4h8QqG+LQSkX
RAT1D3E4wRTSVcsx3Anwgc1XSdRPwfHMBk4BSLl8i40luiBm84StfzXdoF09oQPM
C/3cOFSy0W0LEABQULOcInBAxak0XsueCiu87049ohenjV5V4ULpTckCgYEA+q94
ylJ+Y85DL2NT3FyOwN9GbCX6bq9Y9PBXynqqk24fg1jXRNuohTfX034UBH2YG1pq
ajy5dpAzNJazbIsjW9M36ltFoy9nXdsjF8Z8cneGq/ZwTcNLJII0rFHK/7uxfAj1
28OsXAvIe86hKw5HKKqRasEAKOSfUppvYzOfe78CgYEA7MEIHSlLqvKPgjefId8Q
kNcSx3jGh+CTE9WlMkCj9HywvRhfxXDbiRXxYht7A6CJaF7cCvL//+w5oC/I8g6X
rcd1xfFvnBm5zLn6rHHQqs8UTn/0JbzhLNg/knWF6T/tDZ59+bdT2cY18NUVibO0
iHYqWkMWF56UAacsxdyooqECgYBIXvAYOMiUN6/dtmc3buEnfU3vWud5nNWpoNk3
c0JbXadrW/KJxoBYNU7xl6xfv4JyIyAlm3JPcEHYJMmXxHNoxwmVdtQb0EufJOx0
qLC0uxz9+B9j08WVvKFIPjTEr4MFs/CGiW7xA9XVKEoPDAgvDU796soJBDeauUr+
8KBSMQKBgHzmJuii3q7SFmisxk7gqpFC63xwGRhUKDY30Dc3ogBhI2VlE96iylrn
KSU0SyVQsw1vZPqSfcFx3i4FgbNa6d6QS1tZnaruNtxIwVjx/t2Gnzgioc/0tnhR
ux0zgLEqrs60sQKgD2oJRN6HcJZwvgK/p+Hl6nnNM4cZxThHPkvh
-----END RSA PRIVATE KEY-----"""

    k_file = NamedTemporaryFile(delete=False)
    k_file.write(key)
    k_file.flush()

    return k_file


# pylint: disable=unused-argument
def test_export(
    exporter, backend_db, mocker, clear_vaccinations_table, clear_audits_table
):  # pylint: disable=redefined-outer-name
    insert_vaccinations(backend_db)

    # @TODO: Get this to work with the MockBox instead of patching
    mocker.patch('tools.create_csv.ExportRow._encrypt', return_value=json.dumps({}))

    exported_res = exporter.export(datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")), False, False)
    data, export_vaccinations, total_rows = (
        exported_res.csv_content,
        exported_res.export_vaccinations,
        exported_res.total_rows,
    )

    expected_data = (
        "Header;CIMS-2.0;B0001;197001010000;5\n"
        "123456789;;01-01-1970;;;de Vries;;;;01-02-2021;2924528;EJ6795;123456789;1;\n"
        "111111111;;01-01-1970;;;Flodder;;;;12-01-2021;2924528;EJ6796;987654321;2;\n"
        "111111111;;01-01-1970;;;Flodder;;;;12-01-2021;2924528;EM0477;987654321;2;\n"
        "111111111;;01-01-1970;;;Flodder;;;;18-01-2021;2924528;EJ6134;987654321;2;BS01\n"
        "111111111;;31-12-1971;;;Flodder;;;;18-01-2021;2924528;300042698;987654321;2;BS02\n"
    )
    vaccination_ids = [vaccination.vaccination_id for vaccination in export_vaccinations]

    assert data == expected_data
    assert vaccination_ids == [1, 2, 3, 4, 5]
    assert total_rows == 6

    exporter.mark(
        [
            dut.ExportResultVaccination(1, 1, 'fake_hash'),
            dut.ExportResultVaccination(2, 2, 'fake_hash'),
            dut.ExportResultVaccination(3, 3, 'fake_hash'),
            dut.ExportResultVaccination(4, 4, 'fake_hash'),
            dut.ExportResultVaccination(5, 5, 'fake_hash'),
        ],
        datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")),
        "testRecipient",
        "testInitiator",
        False,
    )
    exporter.update_vaccinations('somefile', export_vaccinations)

    # 'None' is a broken vaccination entry so it's correct it won't be updated
    assert read_vaccinations_table_cims_id(backend_db) == [
        [None],
        ['somefile;1'],
        ['somefile;2'],
        ['somefile;3'],
        ['somefile;4'],
        ['somefile;5'],
    ]

    audits = read_audit_table(backend_db)
    assert audits == [
        ['automated export', '{}', '050001', 'READ', True, 1, False],
        ['automated export', '{}', '050001', 'READ', True, 2, False],
        ['automated export', '{}', '050001', 'READ', True, 3, False],
        ['automated export', '{}', '050001', 'READ', True, 4, False],
        ['automated export', '{}', '050001', 'READ', True, 5, False],
    ]
    assert len(audits) == 5


# pylint: disable=unused-argument
def test_export210(exporter, backend_db, clear_vaccinations_table):  # pylint: disable=redefined-outer-name
    insert_vaccinations(backend_db, 'no-opt-in')

    exported_res = exporter.export(datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")), True, False)
    data, _, total_rows = exported_res.csv_content, exported_res.export_vaccinations, exported_res.total_rows

    expected_data = (
        "Header;CIMS210-1.0;B0001;197001010000;4\n"
        "1;NL;12-01-2021;2924528;EJ6796;2\n"
        ";NL;12-01-2021;2924528;EM0477;3\n"
        ";NL;18-01-2021;2924528;EJ6134;BS01\n"
        ";NL;18-01-2021;2924528;300042698;BS02\n"
    )

    assert data == expected_data
    assert total_rows == 5

    clear_tables(backend_db)


# pylint: disable=redefined-outer-name, disable=unused-argument
def test_mark(exporter, backend_db, clear_vaccinations_table):
    insert_vaccinations(backend_db)

    exporter.mark(
        [
            dut.ExportResultVaccination(1, 1, 'fake_hash'),
            dut.ExportResultVaccination(2, 2, 'fake_hash'),
            dut.ExportResultVaccination(3, 3, 'fake_hash'),
            dut.ExportResultVaccination(4, 4, 'fake_hash'),
            dut.ExportResultVaccination(5, 5, 'fake_hash'),
        ],
        datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")),
        "testRecipient",
        "testInitiator",
        False,
    )

    assert read_exported_table(backend_db) == [
        [1, datetime(1970, 1, 1, 0, 0), 'testRecipient', 'testInitiator', False, 'fake_hash'],
        [2, datetime(1970, 1, 1, 0, 0), 'testRecipient', 'testInitiator', False, 'fake_hash'],
        [3, datetime(1970, 1, 1, 0, 0), 'testRecipient', 'testInitiator', False, 'fake_hash'],
        [4, datetime(1970, 1, 1, 0, 0), 'testRecipient', 'testInitiator', False, 'fake_hash'],
        [5, datetime(1970, 1, 1, 0, 0), 'testRecipient', 'testInitiator', False, 'fake_hash'],
    ]


def test_encrypt(cert_file, key_file):  # pylint: disable=redefined-outer-name
    test_data = "The quick brown fox jumps over the lazy cat."

    result = dut.encrypt(test_data, cert_file.name)
    decrypted_data = decrypt(result, key_file.name)

    assert test_data == decrypted_data


def test_hash(
    exporter, backend_db, mocker, clear_vaccinations_table, clear_audits_table
):  # pylint: disable=redefined-outer-name
    insert_vaccinations(backend_db)

    # @TODO: Get this to work with the MockBox instead of patching
    mocker.patch('tools.create_csv.ExportRow._encrypt', return_value=json.dumps({}))

    exported_res = exporter.export(datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")), False, False)

    hashes = [vaccination.sh256 for vaccination in exported_res.export_vaccinations]
    expected_hashes = [
        '8de4d614e63f152d901733da0d7fe197b10d0591e7cd0e7544ac14148a169022',
        '3c9934c7f0723951518db019b5505f17c580745280b5a9283519a0c6f73c3307',
        '1e447978bb75eab525d188c3f7b6f293342f4b580fb97c832e91ee5a2971e15f',
        '2c6c7d3a7b6058958eaa980aaef3bba105ebbd23eebd2de06f2888de5a090fb9',
        'a90bd8f8f37342cc36345feb21bbc1801b5b3710d541c8b4908d3d7004d6050f',
    ]

    assert hashes == expected_hashes
