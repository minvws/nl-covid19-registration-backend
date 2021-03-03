import time
import unittest
from unittest.mock import MagicMock

from app.harrie5.model import Vaccination
from app.harrie5.streams._util import monitor_threads
from app.harrie5.modules.notify import Notify


class TestThreading(unittest.TestCase):
    def test_sample(self):
        inoutqueue = MagicMock()
        inoutqueue.get.side_effect = Exception('Crashed')
        testthread = Notify(Vaccination, inoutqueue)
        threads = {"main": (testthread, testthread.__initargs__)}  # pylint: disable=no-member
        time.sleep(1)  # Thread heeft 1 seconden~ nodig om te crashen
        monitor_threads(threads)
        # Thread should be running again.
        self.assertTrue(threads['main'][0].is_alive)
        self.assertNotEqual(id(testthread), id(threads['main'][0]))
