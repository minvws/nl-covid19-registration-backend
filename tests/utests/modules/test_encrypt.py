import uuid
import queue
import json

from unittest.mock import patch
import pytest

from nacl.encoding import Base64Encoder

from app.harrie5.models.vaccination import Vaccination
from app.harrie5.modules.encrypt import Encrypt

from app.harrie5.config import config

from ...resources.mock_preencrypt_vaccinations import (
    sedula_encrypt_entry_json,
    bsn_encrypt_entry_json,
    nooptin_encrypt_entry_json,
)  # pylint: disable=line-too-long

QUEUE_LIMIT = config['DEFAULT']['queuelimit']


def vaccination_message(enc_json):
    pre_encrypt_msg = Vaccination(
        uuid=enc_json['uuid'],
        error_queue=queue.Queue(QUEUE_LIMIT),
        payload=enc_json['payload'],
        rsa_decrypted=enc_json['rsa_decrypted'],
        ec_decrypted=enc_json['ec_decrypted'],
        validations=enc_json['validations'],
        stage=enc_json['stage'],
    )
    return pre_encrypt_msg


def set_rand_uuid(msg):
    ruuid = str(uuid.uuid4())
    setattr(msg, 'uuid', ruuid)
    msg.payload['id'] = ruuid


@pytest.fixture
def bsn_vaccination_msg():
    return vaccination_message(bsn_encrypt_entry_json)


@pytest.fixture
def nooptin_vaccination_msg():
    return vaccination_message(nooptin_encrypt_entry_json)


@pytest.fixture
def sedula_vaccination_msg():
    return vaccination_message(sedula_encrypt_entry_json)


@pytest.fixture(params=[bsn_encrypt_entry_json, nooptin_encrypt_entry_json, sedula_encrypt_entry_json])
def vaccinations_messages(request):
    return vaccination_message(request.param)


@pytest.fixture
def encrypt_module(eckeyfile):
    with patch.dict(config['DEFAULT'], {'encrypt_key_file': eckeyfile.name}):
        in_queue = queue.Queue()
        enc_module = Encrypt(Vaccination, in_queue)

    yield enc_module
    enc_module.stop()


def decrypt(box, ctext, nonce) -> str:
    nonce = Base64Encoder.decode(nonce)
    enc_data = box.decrypt(ctext, nonce, encoder=Base64Encoder)
    return enc_data.decode()


# pylint: disable=redefined-outer-name
def test_vaccination_payload_conditions(encrypt_module, vaccinations_messages):
    enc_data_location = Vaccination.config['enc_blob_name']  # pylint: disable=unsubscriptable-object
    orig_msg_location = Vaccination.config['enc_original_payload']  # pylint: disable=unsubscriptable-object

    # Preconditions
    assert 'keyid_server' in getattr(vaccinations_messages, enc_data_location)
    assert 'keyid_client' in getattr(vaccinations_messages, enc_data_location)
    assert 'registration' in getattr(vaccinations_messages, enc_data_location)
    orig_payload = getattr(vaccinations_messages, enc_data_location)

    # Process
    encrypt_module.process(vaccinations_messages)

    # Post conditions
    assert json.dumps(orig_payload) == getattr(vaccinations_messages, orig_msg_location)

    assert 'keyid_server' not in getattr(vaccinations_messages, enc_data_location)
    assert 'keyid_client' not in getattr(vaccinations_messages, enc_data_location)
    assert 'registration' not in getattr(vaccinations_messages, enc_data_location)

    assert 'ctext' in getattr(vaccinations_messages, enc_data_location)
    assert 'nonce' in getattr(vaccinations_messages, enc_data_location)
    assert 'keyid' in getattr(vaccinations_messages, enc_data_location)


# pylint: disable=redefined-outer-name
def test_vaccination_payload_encrypted(encrypt_module, vaccinations_messages, monkeypatch):
    enc_data_location = Vaccination.config['enc_blob_name']  # pylint: disable=unsubscriptable-object

    mock_encrypted_fields = ['test_field_1', 'test_field_2']
    mock_plaintext_values = ['value1', 'value2']

    field_to_path = (
        'encrypted_fields'
        if not vaccinations_messages.type_of_identification == 'sedula'
        else 'encrypted_sedula_fields'
    )  # pylint: disable=line-too-long
    monkeypatch.setattr(encrypt_module, field_to_path, mock_encrypted_fields)
    for mock_field, mock_value in zip(mock_encrypted_fields, mock_plaintext_values):
        setattr(vaccinations_messages, mock_field, mock_value)
        encrypt_module.process(vaccinations_messages)

    enc_payload = json.loads(getattr(vaccinations_messages, enc_data_location))
    decrypted = decrypt(encrypt_module.box, enc_payload['ctext'], enc_payload['nonce'])
    decrypted = json.loads(decrypted)
    for mock_field, mock_value in zip(mock_encrypted_fields, mock_plaintext_values):
        assert decrypted[mock_field] == mock_value


# pylint: disable=redefined-outer-name
def test_digest_same_nooptin(encrypt_module, nooptin_vaccination_msg):
    second_nooptin = vaccination_message(nooptin_encrypt_entry_json)
    set_rand_uuid(second_nooptin)

    target_digest = encrypt_module.target_digest

    encrypt_module.process(nooptin_vaccination_msg)
    encrypt_module.process(second_nooptin)

    first_digest = getattr(nooptin_vaccination_msg, target_digest)
    second_digest = getattr(second_nooptin, target_digest)
    assert first_digest != second_digest


# pylint: disable=redefined-outer-name
def test_digest_same_bsn(encrypt_module, bsn_vaccination_msg):
    second_bsn = vaccination_message(bsn_encrypt_entry_json)
    set_rand_uuid(second_bsn)

    target_digest = encrypt_module.target_digest

    encrypt_module.process(bsn_vaccination_msg)
    encrypt_module.process(second_bsn)

    first_digest = getattr(bsn_vaccination_msg, target_digest)
    second_digest = getattr(second_bsn, target_digest)
    assert first_digest == second_digest
