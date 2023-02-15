# pylint: disable=too-few-public-methods
class MockDecrypt:
    def __init__(self, mock_data):
        self.mock_data = mock_data

    def decode(self):
        return self.mock_data


class MockEncrypt:
    def __init__(self, mock_data):
        self.mock_data = mock_data

    def decode(self):
        return self.mock_data


# pylint: disable=too-few-public-methods
class MockBox:
    def __init__(self, mock_data=None):
        self.mock_data = mock_data

    # pylint: disable=unused-argument
    def decrypt(self, encrypted_data, *args, **kwargs):
        return MockDecrypt(self.mock_data if self.mock_data else encrypted_data)

    def encrypt(self, *args, **kwargs):
        return MockEncrypt(self.mock_data)
