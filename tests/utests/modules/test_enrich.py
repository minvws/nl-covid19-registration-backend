from unittest.mock import MagicMock
import queue

import pytest

from app.harrie5.config import config
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.modules.enrich import Enrich

from ..resources.mock_preenrich import sedula_enrich_entry_json, bsn_enrich_entry_json, nooptin_enrich_entry_json

QUEUE_LIMIT = config['DEFAULT']['queuelimit']

@pytest.fixture
def vaccination_enrich_module():
    in_queue = queue.Queue(QUEUE_LIMIT)
    enr_mod = Enrich(Vaccination, in_queue)
    return enr_mod

def vaccination_message(enc_json):
    pre_enrich_msg = Vaccination(
        uuid=enc_json['uuid'],
        error_queue=queue.Queue(QUEUE_LIMIT),
        payload= enc_json['payload'],
        rsa_decrypted=enc_json['rsa_decrypted'],
        ec_decrypted=enc_json['ec_decrypted'],
        validations=enc_json['validations'],
        stage=enc_json['stage']
    )
    return pre_enrich_msg


@pytest.fixture
def bsn_vaccination_msg():
    return vaccination_message(bsn_enrich_entry_json)

@pytest.fixture
def nooptin_vaccination_msg():
    return vaccination_message(nooptin_enrich_entry_json)

@pytest.fixture
def sedula_vaccination_msg():
    return vaccination_message(sedula_enrich_entry_json)

@pytest.fixture(scope='function', params=[bsn_enrich_entry_json, nooptin_enrich_entry_json, sedula_enrich_entry_json])
def vaccination_messages(request):
    return vaccination_message(request.param)

# pylint: disable=redefined-outer-name
def test_enrich_plugin_calls(vaccination_enrich_module, vaccination_messages, monkeypatch):
    mock_plugin = MagicMock()
    mock_plugin.transformargs.return_value = ['bsn']

    monkeypatch.setattr(vaccination_enrich_module, 'transformers', {'mock': mock_plugin})
    vaccination_enrich_module.process(vaccination_messages)
    mock_plugin.transformargs.assert_called_once()
    mock_plugin.transform.assert_called_once()

# pylint: disable=redefined-outer-name
def test_vacc_double_values_overwrite_single(vaccination_enrich_module, vaccination_messages, monkeypatch):
    mock_plugin = MagicMock()
    mock_plugin.transformargs.return_value = ['date_of_birth']
    mock_plugin.transform.return_value = {'year_of_birth': None}

    monkeypatch.setattr(vaccination_enrich_module, 'transformers', {
        'mock': mock_plugin,
    })

    vaccination_enrich_module.process(vaccination_messages)
    assert vaccination_messages.year_of_birth is None

# pylint: disable=redefined-outer-name
def test_vacc_double_values_overwrite_order1(vaccination_enrich_module, vaccination_messages, monkeypatch):
    first_mock_plugin = MagicMock()
    first_mock_plugin.transformargs.return_value = ['date_of_birth']
    first_mock_plugin.transform.return_value = {'year_of_birth': '2010'}

    second_mock_plugin = MagicMock()
    second_mock_plugin.transformargs.return_value = ['date_of_birth']
    second_mock_plugin.transform.return_value = {'year_of_birth': None}

    monkeypatch.setattr(vaccination_enrich_module, 'transformers', {
        'first_mock': first_mock_plugin,
        'second_mock': second_mock_plugin
    })

    vaccination_enrich_module.process(vaccination_messages)
    assert vaccination_messages.year_of_birth == '2010'

def test_vacc_double_values_overwrite_order2(vaccination_enrich_module, vaccination_messages, monkeypatch):
    first_mock_plugin = MagicMock()
    first_mock_plugin.transformargs.return_value = ['date_of_birth']
    first_mock_plugin.transform.return_value = {'year_of_birth': None}

    second_mock_plugin = MagicMock()
    second_mock_plugin.transformargs.return_value = ['date_of_birth']
    second_mock_plugin.transform.return_value = {'year_of_birth': '2010'}

    monkeypatch.setattr(vaccination_enrich_module, 'transformers', {
        'first_mock': first_mock_plugin,
        'second_mock': second_mock_plugin
    })

    vaccination_enrich_module.process(vaccination_messages)
    assert vaccination_messages.year_of_birth == '2010'

def test_vacc_non_existent_field_transform(vaccination_enrich_module, vaccination_messages, monkeypatch):
    mock_plugin = MagicMock()
    mock_plugin.transformargs.return_value = ['surely_doesnt_exist']
    mock_plugin.transform.return_value = {'year_of_birth': None}

    monkeypatch.setattr(vaccination_enrich_module, 'transformers', {
        'mock': mock_plugin,
    })

    vaccination_enrich_module.process(vaccination_messages)
    #TODO: Discuss. No error is thrown, is this behavior we want?

@pytest.mark.skip(reason='TODO! Account request flow.')
def test_acc_request_enrich_special_transargs():
    mock_plugin = MagicMock()
    mock_plugin.transformargs.return_value = ['organisations[].kvk_info.kvkNumber']
