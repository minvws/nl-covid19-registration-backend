class MockDatabaseCursor:
    def __init__(self, parent, mock_data):
        self.mock_data = mock_data
        self.parent = parent

    def execute(self, query, values=None):
        self.parent.history.append((query, values))

    def fetchall(self):
        return self.mock_data

    def __enter__(self):
        return MockDatabaseCursor(self.parent, self.mock_data)

    # pylint: disable=unused-argument
    def __exit__(self, *args):
        pass


class MockDatabaseConnection:
    def __init__(self, mock_data):
        self.mock_data = mock_data
        self.history = []

    def cursor(self):
        return MockDatabaseCursor(self, self.mock_data)

    def commit(self):
        pass

    def rollback(self):
        pass
