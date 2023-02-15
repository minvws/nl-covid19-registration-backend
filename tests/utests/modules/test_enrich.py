from unittest.mock import MagicMock
import queue

import pytest

from app.harrie5.config import config
from app.harrie5.models.vaccination import Vaccination
from app.harrie5.models.accountrequest import AccountRequest
from app.harrie5.modules.enrich import Enrich

from ...resources.mock_preenrich_vaccinations import (
    sedula_enrich_entry_json,
    bsn_enrich_entry_json,
    nooptin_enrich_entry_json,
)
from ...resources.mock_preenrich_account_requests import account_request_json_phyisician

QUEUE_LIMIT = int(config['DEFAULT']['queuelimit'])


@pytest.fixture
def vaccination_enrich_module():
    in_queue = queue.Queue(QUEUE_LIMIT)
    enr_mod = Enrich(Vaccination, in_queue)
    yield enr_mod
    enr_mod.stop()


@pytest.fixture
def account_request_enrich_module():
    in_queue = queue.Queue(QUEUE_LIMIT)
    enr_mod = Enrich(AccountRequest, in_queue)
    yield enr_mod
    enr_mod.stop()


def vaccination_message(enc_json):
    pre_enrich_msg = Vaccination(
        uuid=enc_json['uuid'],
        error_queue=queue.Queue(QUEUE_LIMIT),
        payload=enc_json['payload'],
        rsa_decrypted=enc_json['rsa_decrypted'],
        ec_decrypted=enc_json['ec_decrypted'],
        validations=enc_json['validations'],
        stage=enc_json['stage'],
    )
    return pre_enrich_msg


def account_request_message(enc_json):
    return AccountRequest(
        uuid=enc_json['uuid'],
        error_queue=queue.Queue(QUEUE_LIMIT),
        payload=enc_json['payload'],
        rsa_decrypted=enc_json['rsa_decrypted'],
        ec_decrypted=enc_json['ec_decrypted'],
        validations=enc_json['validations'],
        stage=enc_json['stage'],
    )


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


@pytest.fixture
def account_request_msg():
    return account_request_message(account_request_json_phyisician)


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

    monkeypatch.setattr(
        vaccination_enrich_module,
        'transformers',
        {
            'mock': mock_plugin,
        },
    )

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

    monkeypatch.setattr(
        vaccination_enrich_module, 'transformers', {'first_mock': first_mock_plugin, 'second_mock': second_mock_plugin}
    )

    vaccination_enrich_module.process(vaccination_messages)
    assert vaccination_messages.year_of_birth == '2010'


def test_vacc_double_values_overwrite_order2(vaccination_enrich_module, vaccination_messages, monkeypatch):
    first_mock_plugin = MagicMock()
    first_mock_plugin.transformargs.return_value = ['date_of_birth']
    first_mock_plugin.transform.return_value = {'year_of_birth': None}

    second_mock_plugin = MagicMock()
    second_mock_plugin.transformargs.return_value = ['date_of_birth']
    second_mock_plugin.transform.return_value = {'year_of_birth': '2010'}

    monkeypatch.setattr(
        vaccination_enrich_module, 'transformers', {'first_mock': first_mock_plugin, 'second_mock': second_mock_plugin}
    )

    vaccination_enrich_module.process(vaccination_messages)
    assert vaccination_messages.year_of_birth == '2010'


def test_vacc_non_existent_field_transform(vaccination_enrich_module, vaccination_messages, monkeypatch):
    mock_plugin = MagicMock()
    mock_plugin.transformargs.return_value = ['surely_doesnt_exist']
    mock_plugin.transform.return_value = {'year_of_birth': None}

    monkeypatch.setattr(
        vaccination_enrich_module,
        'transformers',
        {
            'mock': mock_plugin,
        },
    )

    vaccination_enrich_module.process(vaccination_messages)
    # TODO: Discuss. No error is thrown, is this behavior we want?


def test_acc_request_enrich_special_transargs(account_request_enrich_module, account_request_msg, monkeypatch):
    mock_plugin_remove_bsn = MagicMock()
    mock_plugin_remove_bsn.transformargs.return_value = ['bsn']
    mock_plugin_remove_bsn.transform.return_value = {'bsn': None}

    monkeypatch.setattr(
        account_request_enrich_module,
        'transformers',
        {
            'mock': mock_plugin_remove_bsn,
        },
    )

    account_request_enrich_module.process(account_request_msg)
    assert account_request_msg.bsn == '987654321'
