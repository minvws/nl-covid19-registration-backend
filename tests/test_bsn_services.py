import os
import unittest
import time

from app.harrie5.config import config
from app.harrie5.services.bsn.models import Persoon, Adres
from app.harrie5.services.bsn import (
    BSNOpvragenVerifierenService,
    BSNOpvragenService,
    InvalidSearchPathException,
)

config.read("harrie5.conf")


class TestBSNOpvragenVerifieren(unittest.TestCase):
    def setUp(self) -> None:
        self.service = BSNOpvragenVerifierenService()

    def test_bsn_fails(self):
        persoon = Persoon(BSN='123')
        self.assertRaises(ValueError, self.service.test, persoon)

    def test_zoekpad_fails(self):
        persoon = Persoon(BSN='123456782', Geboorteplaats='Lutjebroek')
        self.assertRaises(InvalidSearchPathException, self.service.test, persoon)

    @unittest.skipIf(not os.path.isfile(config['bsn']['cert']), 'BSN cert not found')
    def test_persona_good(self):
        persona = [
            Persoon(
                BSN='123456782',
                Geboortedatum='20010000',
                Geslachtsnaam='Test_Geslachtsnaam',
                Geslachtsaanduiding=gender,
            )
            for gender in ['M', 'V']
        ]
        for persoon in persona:
            isok, errors = persoon.validate()
            if not isok:
                raise ValueError(f'failed to validate Persoon {persoon} because of {errors}')

        results = [self.service.test(p) for p in persona]

        self.assertTrue(
            any([r['Geboortedatum'].Werkelijk[:4] != r['Geboortedatum'].Opgegeven[:4] for r in results]),
            'should have at least one year of birth equal to query',
        )
        self.assertTrue(
            any([not r['Geslachtsnaam'].Afwijkend for r in results]),
            'should have at least one where birth surname not differs, according to them',
        )
        self.assertTrue(
            any([r['Geslachtsnaam'].Opgegeven == r['Geslachtsnaam'].Werkelijk for r in results]),
            'should have at least one where birth surname is equal to the one passed',
        )

    def test_different_values(self):
        _persoon = Persoon(
            BSN='123456782',
            Voornamen='Jan',
            VoorvoegselGeslachtsnaam='van der',
            Geslachtsnaam='Test_Geslachtsnaam',
            Geboortedatum='20000229',
            Geboorteplaats='Test_Geboorteplaats',
            Geboorteland='Test_Geboorteland',
            Geslachtsaanduiding='M',
        )
        _adres = Adres(Huisnummer="28", Postcode="1234AB")
        # TODO: asserting Afwijkend fails on the TestTool API
        # afwijkend, resultaat = self.service.test(persoon, adres)
        # self.assertTrue(afwijkend)
        # for k in dir(persoon):
        #     if k.startswith('__'):
        #         continue
        #
        #     self.assertEqual(persoon.__getattribute__(k), resultaat[k].Opgegeven,
        #         msg=f'for {k}: opgegeven "{resultaat[k].Opgegeven}", persoon "{persoon.__getattribute__(k)}"')
        # if resultaat[k].Afwijkend:
        #     self.assertNotEqual(persoon.__getattribute__(k), resultaat[k].Werkelijk,
        #     msg=f'for {k}: werkelijk "{resultaat[k].Werkelijk}", persoon "{persoon.__getattribute__(k)}"')
        # else:
        #     self.assertEqual(persoon.__getattribute__(k), resultaat[k].Werkelijk,
        #     msg=f'for {k}: werkelijk "{resultaat[k].Werkelijk}", persoon "{persoon.__getattribute__(k)}"')


class TestBSNOpvragenService(unittest.TestCase):
    def setUp(self) -> None:
        self.service = BSNOpvragenService()

    def test_bsn_fails(self):
        self.assertRaises(ValueError, self.service.request, '123')

    @unittest.skipIf(not os.path.isfile(config['bsn']['cert']), 'BSN cert not found')
    def test_bsn_good(self):
        res = self.service.request('123456782')
        self.assertEqual(res['BSN'].Werkelijk, '123456782')
        self.assertEqual(res['Voornamen'].Werkelijk, 'Test_Voornamen')
        self.assertEqual(res['Huisnummertoevoeging'].Werkelijk, 'III')
        self.assertEqual(res['LandVanwaarIngeschreven'].Werkelijk, 'Test_Land vanwaar ingeschreven')

    @unittest.skipIf(not os.path.isfile(config['bsn']['cert']), 'BSN cert not found')
    def test_service_caching(self):
        timer0 = time.perf_counter()
        _ = self.service.request('123456782')
        timer1 = time.perf_counter()
        _ = self.service.request('123456782')
        timer2 = time.perf_counter()
        self.assertLess(timer2 - timer1, timer1 - timer0)
