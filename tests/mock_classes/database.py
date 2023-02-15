class MockDatabaseCursor:
    def __init__(self, parent, mock_data):
        self.mockData = mock_data
        self.parent = parent

    def execute(self, query, values=None):
        self.parent.history.append((query, values))

    def fetchall(self):
        return self.mockData

    def __enter__(self):
        return MockDatabaseCursor(self.parent, self.mockData)

    def __exit__(self, _a, _b, _c):
        pass


class MockDatabaseConnection:
    def __init__(self, mock_data):
        self.mockData = mock_data
        self.history = []

    def cursor(self):
        return MockDatabaseCursor(self, self.mockData)

    def commit(self):
        pass

    def rollback(self):
        pass
