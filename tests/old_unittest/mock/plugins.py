class MockTransformer:

    # pylint: disable=dangerous-default-value
    def __init__(self, mock_data=None, args=[]):
        self.mock_data = mock_data
        self.args = args

    def transformargs(self):
        return self.args

    # pylint: disable=unused-argument
    def transform(self, *args):
        return self.mock_data


# pylint: disable=too-few-public-methods
class MockPlugins:
    # pylint: disable=dangerous-default-value
    def __init__(self, transformers={}):
        self.transformers = transformers
