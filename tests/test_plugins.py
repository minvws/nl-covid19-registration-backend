import unittest
from app.harrie5.plugins import pluginlist


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for name, plugin in pluginlist.items():
        testName = '{}Test'.format(name.capitalize())
        if hasattr(plugin, testName):
            tests = loader.loadTestsFromTestCase(getattr(plugin, testName))
            suite.addTest(tests)
    return suite
