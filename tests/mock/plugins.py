class MockTransformer:
    def __init__(self, mockData=None, args=[]):  # pylint: disable=dangerous-default-value
        self.mockdata = mockData
        self.args = args

    def transformargs(self):
        return self.args

    def transform(self, *_args):
        return self.mockdata

class MockPlugins:  # pylint: disable=too-few-public-methods
    def __init__(self, transformers={}):  # pylint: disable=dangerous-default-value
        self.transformers = transformers
