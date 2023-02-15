import queue
from datetime import datetime, timedelta

from unittest.mock import MagicMock, call
import psycopg2  # pylint: disable=unused-import #noqa: F401

from app.harrie5.config import config

from app.harrie5.models.exporttobrbajob import ExportToBrbaJob
from app.harrie5.modules.brbaexport import BrBaExport

from ...utils.regexmatcher import RegexMatcher


def create_test_class(mocker):
    mocker.patch('app.harrie5.modules.brbaexport.EncryptionService.__init__', return_value=None)

    mock_requests = mocker.patch('app.harrie5.modules.brbaexport.requests', autospec=True)

    mock_requests.get.return_value.status_code = 200
    mock_requests.get.return_value.content = '{"data":"blaat"}'

    mocker.patch.dict(config[ExportToBrbaJob.name], {'export_recipient': 'test_export_recipient'})
    mocker.patch.dict(config[ExportToBrbaJob.name], {'export_initiator': 'test_export_initiator'})
    return BrBaExport(ExportToBrbaJob, queue.Queue, None)


def test_pub_key_property(mocker):
    test_class = create_test_class(mocker)

    expected = "blaat"
    actual = test_class.pub_key

    assert expected == actual


def test_get_exported_row(mocker):
    test_class = create_test_class(mocker)
    values = test_class.get_exported_row('123245')

    assert values[0] == '123245'
    assert values[1] - datetime.now() < timedelta(seconds=10)
    assert values[2] == 'test_export_recipient'
    assert values[3] == 'test_export_initiator'


def test_process(mocker):  # pylint: disable=too-many-locals
    test_class = create_test_class(mocker)

    mock_db = mocker.patch('app.harrie5.modules.brbaexport.BrBaExport.db')
    mock_process_entry = mocker.patch("app.harrie5.modules.brbaexport.BrBaExport.process_entry")
    mock_get_exported_row = mocker.patch("app.harrie5.modules.brbaexport.BrBaExport.get_exported_row")
    mock_submit = mocker.patch("app.harrie5.modules.brbaexport.BrBaExport.submit")

    collection = MagicMock()

    row1 = MagicMock()
    row2 = MagicMock()
    row3 = MagicMock()
    row4 = MagicMock()

    dict1 = {"id": "a_id", "column": "field"}
    dict2 = {"id": "another_id2", "column": "field"}
    dict3 = {"id": "another_id3", "column": "field"}
    dict4 = {"id": "another_id4", "column": "field"}

    row1.as_dict.return_value = dict1
    row2.as_dict.return_value = dict2
    row3.as_dict.return_value = dict3
    row4.as_dict.return_value = dict4

    collection.rows = [row1, row2, row3, row4]

    test_class.process(collection)

    mock_process_entry_calls = [call([], dict1, 0), call([], dict2, 1), call([], dict3, 2), call([], dict4, 3)]
    write_exported_calls = [call(dict1['id']), call(dict2['id']), call(dict3['id']), call(dict4['id'])]

    mock_process_entry.assert_has_calls(mock_process_entry_calls)
    mock_get_exported_row.assert_has_calls(write_exported_calls)
    mock_submit.assert_called_once()
    mock_db.create_batch.assert_called_once()

    found_regex = mock_db.create_batch.call_args_list[0][0][0] == RegexMatcher(r'^INSERT INTO exported')

    mock_process_entry.assert_has_calls(mock_process_entry_calls)
    mock_get_exported_row.assert_has_calls(write_exported_calls)
    mock_submit.assert_called_once()

    assert found_regex, 'Expected an insert on cursor for exported table'


def test_process_entry(mocker):
    test_class = create_test_class(mocker)

    actual = []
    expected = [{"id": "encrypted", "column": "encrypted"}]

    row = {"id": "a_id", "column": "field"}
    entry = {"row1": row, "payload": "pl"}

    mocker.patch("app.harrie5.modules.brbaexport.EncryptionService.decrypt", return_value="decrypted")
    get_row_from_entry = mocker.patch(
        'app.harrie5.modules.brbaexport' '.BrBaExport.get_row_from_entry', return_value=row
    )
    encrypt_with_pubkey = mocker.patch(
        'app.harrie5.modules.brbaexport' '.EncryptionService.encrypt_with_pubkey', return_value="encrypted"
    )

    test_class.process_entry(actual, entry, 5)

    assert actual == expected

    get_row_from_entry.assert_called_with(entry, "decrypted", 5)

    calls = [call("blaat", "a_id"), call("blaat", "field")]
    encrypt_with_pubkey.assert_has_calls(calls)


def test_get_row_from_entry(mocker):
    test_class = create_test_class(mocker)

    row = {"id": "a_id", "column": "field"}
    entry = {
        "row1": row,
        "payload": "pl",
        "type_of_identification": "vertel-alles-maar-door",
        "first_vaccination": "2021-06-05",
        "second_vaccination": "",
        "applicator": "applic.",
        "lot_number": "124",
        "city": "stad",
        "vaccine_name": "spuit",
        "agb_code": "abc",
        "selection_criterion": "oud",
    }

    decrypted_payload = {
        "bsn": "124",
        "zorgnummer": "znr",
        "date_of_birth": "1990-09-06",
        "surname": "Heer",
        "note": "note-to-self",
    }

    expected = {
        "type": "vertel-alles-maar-door",
        "bsn": None,
        "lot_number": "124",
        "location": "stad",
        "zorgnummer": None,
        "surname": "Heer",
        "date_of_birth": "1990-09-06",
        "date_of_vaccination": "2021-06-05",
        "note": "note-to-self",
        "vaccine_name": "spuit",
        "vaccination_number": 1,
        "agb_code": "abc",
        "applicator": "applic.",
        "applicator_function": None,
        "selection_criterion": "oud",
        "row_number": 321,
        "pubkey": "blaat",
    }

    actual = test_class.get_row_from_entry(entry, decrypted_payload, 321)
    assert actual == expected

    entry["type_of_identification"] = "bsn"
    expected["type"] = "bsn"
    expected["bsn"] = "124"

    actual = test_class.get_row_from_entry(entry, decrypted_payload, 321)
    assert actual == expected

    entry["type_of_identification"] = "znr"
    expected["type"] = "znr"
    expected["bsn"] = None
    expected["zorgnummer"] = "znr"

    actual = test_class.get_row_from_entry(entry, decrypted_payload, 321)
    assert actual == expected
