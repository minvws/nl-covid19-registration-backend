import unittest
from app.harrie5.plugins import Plugins


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite()
    for plugin in Plugins.pluginlist.values():
        for item in dir(plugin):
            if item[-4:] == 'Test':
                item = getattr(plugin, item)
                mytests = loader.loadTestsFromNames(loader.getTestCaseNames(item), item)
                suite.addTest(mytests)
    return suite
