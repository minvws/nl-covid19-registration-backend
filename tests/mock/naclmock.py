class MockDecrypt:  # pylint: disable=too-few-public-methods
    def __init__(self, mockData):
        self.mock_data = mockData

    def decode(self):
        return self.mock_data

class MockBox:  # pylint: disable=too-few-public-methods
    def __init__(self, mock_data=None):
        self.mock_data = mock_data

    def decrypt(self, encrypted_data, _nonce, _encoder):
        return MockDecrypt(self.mock_data if self.mock_data else encrypted_data)
