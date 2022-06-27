import unittest
from subprocess import PIPE, Popen # nosec
from datetime import datetime
from tempfile import NamedTemporaryFile
import json
import pytz

from app.harrie5.config import config

from tools import create_csv as dut
from ...mock_classes.database import MockDatabaseConnection
from ...mock_classes.nacl import MockBox
from ...mock_classes.plugins import MockPlugins, MockTransformer
from ...utils.regexmatcher import RegexMatcher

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
class MockBSNOpvragenService():
    def __init__(self):
        pass

    def request(self, _):
        return {"Geboortedatum": type('obj', (object,), {"Werkelijk": "19700101"})}


class MockChargeNumberService():
    def __init__(self):
        pass

    def to_valid_lot_number(self, lot_number):
        return lot_number

    def get_hpk_code(self, _):
        return "2924528"

    def get_first_delivery_date(self, _):
        return datetime.strptime("2020-01-01", "%Y-%m-%d").date()

    def get_entry_date(self, _):
        return datetime.strptime("2020-01-01", "%Y-%m-%d").date()

    def get_expiration_date(self, _):
        return datetime.strptime("2022-01-01", "%Y-%m-%d").date()


class MockPostcode2Service():
    def __init__(self):
        pass


class TestCreateCsv(unittest.TestCase):
    def setUp(self):
        dut.plugins = MockPlugins({
            'bsn_transform': MockTransformer({
                "date_of_birth": "1970-01-01"
            })
        })
        self.mock_conn = MockDatabaseConnection([
            # First vaccination (vaccination number 1)
            [
                9998, # id
                "mockUUID#1", # external_id
                "mockLotNumber#1", # lot_number
                "123456789", # agb_code
                { # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-02-01",
                            "bsn": "123456789",
                            "surname": "de Vries",
                            "date_of_birth": "2021",
                            "location": "Duckstad"
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk="
                },
                2021, # year_of_birth
                1, # selection_criterion
                datetime.strptime("2021-02-01", "%Y-%m-%d").date(), # first_vaccination
                None, # second_vaccination
                None, # additional vaccination
                1, # vaccination number
                "bsn", # type_of_identification
                None
            ],
            # Second vaccination (vaccination number 2)
            [
                9999, # id
                "mockUUID#2", # external_id
                "mockLotNumber#2", # lot_number
                "987654321", # agb_code
                { # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-02",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael"
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk="
                },
                2021, # year_of_birth
                2, # selection_criterion
                None, # first_vaccination
                datetime.strptime("2021-01-02", "%Y-%m-%d").date(), # second_vaccination
                None, # additional vaccination
                2, # vaccination_number
                "bsn", # type_of_identification
                None
            ],
            # Additional vaccination (vaccination number 3 or more)
            [
                9299, # id
                "mockUUID#3", # external_id
                "mockLotNumber#3", # lot_number
                "987654321", # agb_code
                { # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-02",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael"
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk="
                },
                2021, # year_of_birth
                2, # selection_criterion
                None, # first_vaccination
                None, # second_vaccination
                datetime.strptime("2021-01-02", "%Y-%m-%d").date(), # additional vaccination
                3, # vaccination_number
                "bsn", # type_of_identification
                None
            ],
            # Additional vaccination with booster
            [
                9399,  # id
                "mockUUID#3",  # external_id
                "mockLotNumber#3",  # lot_number
                "987654321",  # agb_code
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-02",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael"
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk="
                },
                2021,  # year_of_birth
                2,  # selection_criterion
                None,  # first_vaccination
                None,  # second_vaccination
                datetime.strptime("2021-01-02", "%Y-%m-%d").date(),  # additional vaccination
                None,  # vaccination_number
                "bsn",  # type_of_identification
                1 # with booster
            ],
            # Additional vaccination with second booster
            [
                9499,  # id
                "mockUUID#3",  # external_id
                "mockLotNumber#3",  # lot_number
                "987654321",  # agb_code
                {  # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-02",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "1971-12-31",
                            "location": "Zonnedael"
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk="
                },
                2021,  # year_of_birth
                2,  # selection_criterion
                None,  # first_vaccination
                None,  # second_vaccination
                datetime.strptime("2021-01-02", "%Y-%m-%d").date(),  # additional vaccination
                None,  # vaccination_number
                "bsn",  # type_of_identification
                2  # with booster
            ],
            # Broken vaccination entry:
            [
                9199, # id
                "mockUUID#4", # external_id
                "mockLotNumber#4", # lot_number
                "987654321", # agb_code
                { # payload
                    "ctext": json.dumps(
                        {
                            "date_of_vaccination": "2021-01-02",
                            "bsn": "111111111",
                            "surname": "Flodder",
                            "date_of_birth": "2021",
                            "location": "Zonnedael"
                        }
                    ),
                    "nonce": "bW9jawo=",
                    "keyid": "ZHVtbXk="
                },
                2021, # year_of_birth
                2, # selection_criterion
                None, # first_vaccination
                None, # second_vaccination
                None, # additional vaccination
                0, # vaccination_number
                "bsn", # type_of_identification
                None
            ],
        ])
        mock_box = MockBox()
        mock_bsn = MockBSNOpvragenService()
        mock_charge = MockChargeNumberService()
        mock_postcode = MockPostcode2Service()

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

        self.cert_file = NamedTemporaryFile()
        self.cert_file.write(cert)
        self.cert_file.flush()

        self.key_file = NamedTemporaryFile()
        self.key_file.write(key)
        self.key_file.flush()

        self.exporter = dut.Exporter(mock_box, self.mock_conn,
                                     datetime.strptime("2020-01-01", "%Y-%m-%d").date(),
                                     mock_bsn, mock_charge, mock_postcode)

    def test_export(self):
        exported_res = self.exporter.export(datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")), False, False)
        data, ids, total_rows = exported_res['data'], exported_res['ids'], exported_res['total_rows']

        expected_data = (
            "Header;CIMS-2.0;B0001;197001010000;5\n"
            "123456789;;01-01-1970;;;de Vries;;;;01-02-2021;2924528;mockLotNumber#1;123456789;1;\n"
            "111111111;;01-01-1970;;;Flodder;;;;02-01-2021;2924528;mockLotNumber#2;987654321;2;\n"
            "111111111;;01-01-1970;;;Flodder;;;;02-01-2021;2924528;mockLotNumber#3;987654321;2;\n"
            "111111111;;01-01-1970;;;Flodder;;;;02-01-2021;2924528;mockLotNumber#3;987654321;2;BS01\n"
            "111111111;;31-12-1971;;;Flodder;;;;02-01-2021;2924528;mockLotNumber#3;987654321;2;BS02\n"
        )

        self.assertEqual(data, expected_data)
        self.assertEqual(ids, [9998,9999, 9299, 9399, 9499])
        self.assertEqual(total_rows, 6)
        self.exporter.mark([], 0, "", "", False) # Dummy mark to write the audit trails
        self.assertTrue(self.mock_conn.history[-1][0] == RegexMatcher(r'^INSERT INTO audit_trails'))

    def test_export210(self):
        exported_res = self.exporter.export(datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")), True, False)
        data, ids, total_rows = exported_res['data'], exported_res['ids'], exported_res['total_rows']

        expected_data = (
            "Header;CIMS210-1.0;B0001;197001010000;5\n"
            "1;NL;01-02-2021;2924528;mockLotNumber#1;1\n"
            "1;NL;02-01-2021;2924528;mockLotNumber#2;2\n"
            ";NL;02-01-2021;2924528;mockLotNumber#3;3\n"
            ";NL;02-01-2021;2924528;mockLotNumber#3;BS01\n"
            ";NL;02-01-2021;2924528;mockLotNumber#3;BS02\n"
        )

        self.assertEqual(data, expected_data)
        self.assertEqual(ids, [9998,9999, 9299, 9399, 9499])
        self.assertEqual(total_rows, 6)

    def test_mark(self):
        self.mock_conn.history = []
        self.exporter.mark([1,2,3,4,5], datetime.utcfromtimestamp(0).replace(tzinfo=pytz.timezone("UTC")), "testRecipient", "testInitiator", False)  # pylint: disable=line-too-long
        _ = self.mock_conn.history.pop(0) # Ignore query
        self.assertEqual(self.mock_conn.history, [
            ('execute insertexport (%s, %s, %s, %s, %s);', (1, datetime(1970, 1, 1, 0, 0, tzinfo=pytz.timezone("UTC")), 'testRecipient', 'testInitiator', 'false')),  # pylint: disable=line-too-long
            ('execute insertexport (%s, %s, %s, %s, %s);', (2, datetime(1970, 1, 1, 0, 0, tzinfo=pytz.timezone("UTC")), 'testRecipient', 'testInitiator', 'false')),  # pylint: disable=line-too-long
            ('execute insertexport (%s, %s, %s, %s, %s);', (3, datetime(1970, 1, 1, 0, 0, tzinfo=pytz.timezone("UTC")), 'testRecipient', 'testInitiator', 'false')),  # pylint: disable=line-too-long
            ('execute insertexport (%s, %s, %s, %s, %s);', (4, datetime(1970, 1, 1, 0, 0, tzinfo=pytz.timezone("UTC")), 'testRecipient', 'testInitiator', 'false')),  # pylint: disable=line-too-long
            ('execute insertexport (%s, %s, %s, %s, %s);', (5, datetime(1970, 1, 1, 0, 0, tzinfo=pytz.timezone("UTC")), 'testRecipient', 'testInitiator', 'false'))   # pylint: disable=line-too-long
        ])

    def test_encrypt(self):
        test_data = "The quick brown fox jumps over the lazy cat."
        result = dut.encrypt(test_data, self.cert_file.name)
        decrypted_data = decrypt(result, self.key_file.name)
        self.assertEqual(test_data, decrypted_data)

    def tearDown(self):
        self.cert_file.close()
        self.key_file.close()
