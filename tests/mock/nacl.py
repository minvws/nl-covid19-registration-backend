class MockDecrypt:
    def __init__(self, mockData):
        self.mockData = mockData
        pass
    
    def decode(self):
        return self.mockData

class MockBox:
    def __init__(self, mockData=None):
        self.mockData = mockData
        pass
    
    def decrypt(self, encryptedData, nonce, encoder):
        return MockDecrypt(self.mockData if self.mockData else encryptedData)
