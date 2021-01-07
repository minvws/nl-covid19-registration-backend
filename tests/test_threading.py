import time
import unittest
from unittest.mock import MagicMock

from app.harrie5.__main__ import monitor_threads
from app.harrie5.modules import Notify

import tests.__init__ as __init__
config = __init__.config


class TestThreading(unittest.TestCase):

    def test_sample(self):
        inoutqueue = MagicMock()
        inoutqueue.get.side_effect = Exception('Crashed')
        testthread = Notify(inoutqueue, config)
        threads = {"main": (testthread, testthread.__initargs__)}
        time.sleep(1)  # Thread heeft 1 seconden~ nodig om te crashen
        monitor_threads(threads)
        # Thread should be running again.
        self.assertTrue(threads['main'][0].is_alive)
        self.assertNotEqual(id(testthread), id(threads['main'][0]))
