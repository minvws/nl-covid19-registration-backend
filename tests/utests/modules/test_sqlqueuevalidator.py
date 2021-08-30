from queue import Queue
from unittest.mock import patch

from app.harrie5.modules.sqlqueuevalidator import SqlQueueValidator


class MockValidateClass():
    def validate_sql(self):
        return "sql_query", ["arguments"]

    def validate(self, message):  # pylint: disable=unused-argument
        return True

    @property
    def fields_data(self):
        return {
            "organisation": "some-uuid"
        }


@patch('psycopg2.connect')
def test_pass_validate(mock_conn):
    mock_conn = mock_conn()
    cursor = mock_conn.cursor().__enter__()

    in_queue = Queue()
    out_queue = Queue()

    test_class = SqlQueueValidator(
        MockValidateClass,
        in_queue,
        out_queue)

    assert out_queue.empty()

    test_class.put_on_out_queue(MockValidateClass())

    cursor.execute.assert_called_with("sql_query", ["arguments"])

    assert not out_queue.empty()


@patch('psycopg2.connect')
def test_not_validate(mock_conn, mocker):
    mock_conn = mock_conn()
    cursor = mock_conn.cursor().__enter__()

    mocker.patch("tests.utests.modules.test_sqlqueuevalidator.MockValidateClass.validate", return_value=False)

    in_queue = Queue()
    out_queue = Queue()

    test_class = SqlQueueValidator(
        MockValidateClass,
        in_queue,
        out_queue)

    assert out_queue.empty()

    test_class.put_on_out_queue(MockValidateClass())

    cursor.execute.assert_called_with("sql_query", ["arguments"])

    assert out_queue.empty()
