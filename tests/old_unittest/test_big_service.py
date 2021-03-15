import unittest

from app.harrie5.config import config
from app.harrie5.services.big import BIGOphalenService

config.read("harrie5.conf")


class TestBIGOphalenService(unittest.TestCase):
    def setUp(self) -> None:
        self.big_service = BIGOphalenService()

    def test_empty_test_record(self):
        self.assertIsNone(self.big_service.retrieve("99999999999"))

    def test_fail_too_short(self):
        self.assertRaises(ValueError, self.big_service.retrieve, "123")

    def test_fail_too_long(self):
        self.assertRaises(ValueError, self.big_service.retrieve, "01234567890123456789")

    def test_fail_non_numeric(self):
        self.assertRaises(ValueError, self.big_service.retrieve, "aapnootmies")

    def test_good(self):
        response = self.big_service.retrieve("89914839301")
        self.assertEqual("Schenkeveld", response['BirthSurname'])
