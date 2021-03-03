import unittest

from app.harrie5.services.kvk import KvKOphalenInschrijvingService


class TestKvKOphalenInschrijving(unittest.TestCase):
    def setUp(self) -> None:
        self.service = KvKOphalenInschrijvingService()

    def test_kvk_good(self):
        self.service.retrieve('90004604')
