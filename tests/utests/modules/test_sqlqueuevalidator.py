from queue import Queue

from app.harrie5.modules.sqlqueuevalidator import SqlQueueValidator


class MockValidateClass:
    def validate_sql(self):
        return "sql_query", ["arguments"]

    def validate(self, message):  # pylint: disable=unused-argument
        return True

    @property
    def fields_data(self):
        return {"organisation": "some-uuid"}


def test_pass_validate(mocker):
    mock_db = mocker.patch('app.harrie5.modules.sqlqueuevalidator.SqlQueueValidator.db')

    in_queue = Queue()
    out_queue = Queue()

    test_class = SqlQueueValidator(MockValidateClass, in_queue, out_queue)

    assert out_queue.empty()

    test_class.put_on_out_queue(MockValidateClass())

    mock_db.execute_query_to_dict.assert_called_with('sql_query', value_map=['arguments'])

    assert not out_queue.empty()


def test_not_validate(mocker):
    mock_db = mocker.patch('app.harrie5.modules.sqlqueuevalidator.SqlQueueValidator.db')
    mocker.patch("tests.utests.modules.test_sqlqueuevalidator.MockValidateClass.validate", return_value=False)

    in_queue = Queue()
    out_queue = Queue()

    test_class = SqlQueueValidator(MockValidateClass, in_queue, out_queue)

    assert out_queue.empty()

    test_class.put_on_out_queue(MockValidateClass())

    mock_db.execute_query_to_dict.assert_called_with("sql_query", value_map=['arguments'])

    assert out_queue.empty()
