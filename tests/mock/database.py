class MockDatabaseCursor:
    def __init__(self, parent, mockData):
        self.mockData = mockData
        self.parent = parent
        pass
    
    def execute(self, query, values=None):
        self.parent.history.append((query, values))
        pass
    
    def fetchall(self):
        return self.mockData
    
    def __enter__(self):
        return MockDatabaseCursor(self.parent, self.mockData)
    
    def __exit__(self, a, b, c):
        pass

class MockDatabaseConnection:
    def __init__(self, mockData):
        self.mockData = mockData
        self.history = []
        pass
    
    def cursor(self):
        return MockDatabaseCursor(self, self.mockData)
    
    def commit(self):
        pass
    
    def rollback(self):
        pass
