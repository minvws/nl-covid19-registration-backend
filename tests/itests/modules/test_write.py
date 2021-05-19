import queue

import pytest

from app.harrie5.config import config
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.modules.write import WriteVaccinations
from app.harrie5.utils.format import compute_identity_hash

from ...resources.mock_prewrite_vaccinations import dossier_vaccination_write_entry_json

QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])

@pytest.fixture
def write_vaccinations():
    test_queue = queue.Queue()
    write_vac = WriteVaccinations(Vaccination, test_queue)
    yield write_vac
    write_vac.stop()

def vaccination_message(enc_json):
    msg = Vaccination(
        uuid=enc_json['uuid'],
        error_queue=queue.Queue(QUEUE_LIMIT),
        payload= enc_json['payload'],
        rsa_decrypted=enc_json['rsa_decrypted'],
        ec_decrypted=enc_json['ec_decrypted'],
        validations=enc_json['validations'],
        stage=enc_json['stage']
    )
    setattr(msg, 'orig_message', enc_json['orig_message'])
    return msg

@pytest.fixture
def dossier_vaccination():
    return vaccination_message(dossier_vaccination_write_entry_json)

# pylint: disable=redefined-outer-name, too-many-locals
def test_write_integration(write_vaccinations, monkeypatch, dossier_vaccination, backend_db):
    monkeypatch.setattr(write_vaccinations, "app_name", "ZKVI")

    bsn_external = compute_identity_hash(dossier_vaccination.bsn,
                                           dossier_vaccination.date_of_birth,
                                           dossier_vaccination.surname).decode()

    pre = 0
    log_sql = "SELECT * FROM audit_trails WHERE bsn_external=%s"
    with backend_db.cursor() as cur:
        cur.execute(log_sql, [bsn_external])
        pre = len(cur.fetchall())

    write_vaccinations.process(dossier_vaccination)

    sql = """SELECT note, first_vaccination, second_vaccination, vaccine_name, lot_number, bsn_external
             FROM dossiers WHERE bsn_external=%s"""

    cursor = backend_db.cursor()
    with cursor as cur:
        cur.execute(sql, (bsn_external,))

        results = cur.fetchall()
        assert len(results) == 1

        note, first_vaccination, second_vaccination, vaccine_name, lot_number, bsn_external_res = results[0]
        first_vaccination = first_vaccination.strftime("%Y-%m-%d")

        assert note != dossier_vaccination.note
        assert first_vaccination == dossier_vaccination.first_vaccination
        assert second_vaccination == dossier_vaccination.second_vaccination
        assert vaccine_name == dossier_vaccination.vaccine_name
        assert lot_number == dossier_vaccination.lot_number
        assert bsn_external_res == bsn_external

        cur.execute(log_sql, [bsn_external])
        assert len(cur.fetchall()) > pre
