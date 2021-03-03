class MockTransformer:
    def __init__(self, mockData=None, args=[]):
        self.mockData = mockData
        self.args = args
    
    def transformArgs(self):
        return self.args
    
    def transform(self, *args):
        return self.mockData

class MockPlugins:
    def __init__(self, transformers={}):
        self.transformers = transformers
