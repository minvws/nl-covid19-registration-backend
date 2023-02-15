import unittest

import configparser

from app.harrie5.services.kvk.mock_services import KvKOphalenInschrijvingServiceMock


class TestKVKOpvragenVerifieren(unittest.TestCase):
    def setUp(self) -> None:
        config = configparser.ConfigParser()
        with open('harrie5.conf', 'r') as config_file:
            config.read_file(config_file)

        self.service = KvKOphalenInschrijvingServiceMock()

    def test_wrong_kvk(self):
        self.assertRaises(ValueError, self.service.retrieve, "not-a-number")
        self.assertRaises(ValueError, self.service.retrieve, "1111")

    def test_correct_kvk(self):
        info = self.service.retrieve("90000552")
        self.assertEqual(info['kvkNumber'], "90000552")
        self.assertEqual(info['json']['product']['maatschappelijkeActiviteit']['naam'], "Local zimelectrics B.V.")

    def test_correct_kvk_but_nothing_found(self):
        info = self.service.retrieve("12345678")
        self.assertIsNone(info)
