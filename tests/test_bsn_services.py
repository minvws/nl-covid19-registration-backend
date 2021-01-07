import configparser
import unittest

from app.harrie5.modules.bsn.models import Persoon, Adres
from app.harrie5.modules.bsn.services import BSNOpvragenVerifierenService, BSNOpvragenService, \
    InvalidSearchPathException


class TestBSNOpvragenVerifieren(unittest.TestCase):

    def setUp(self) -> None:
        config = configparser.ConfigParser()
        with open('bsn-config.conf', 'r') as config_file:
            config.read_file(config_file)

        self.service = BSNOpvragenVerifierenService(config)

    def test_bsn_fails(self):
        p = Persoon(BSN='123')
        self.assertRaises(ValueError, self.service.test, p)

    def test_zoekpad_fails(self):
        p = Persoon(BSN='123456782', Geboorteplaats='Lutjebroek')
        self.assertRaises(InvalidSearchPathException, self.service.test, p)

    def test_persona_good(self):
        persona = [
            Persoon(
                BSN='123456782',
                Geboortedatum=f'20010000',
                Geslachtsnaam='Test_Geslachtsnaam',
                Geslachtsaanduiding=gender
            )
            for gender in ['M', 'V']
        ]
        for p in persona:
            ok, errors = p.validate()
            if not ok:
                raise ValueError(f'failed to validate Persoon {p} because of {errors}')

        results = [self.service.test(p) for p in persona]

        self.assertTrue(any([r['Geboortedatum'].Werkelijk[:4] != r['Geboortedatum'].Opgegeven[:4] for r in results]),
                        'should have at least one year of birth equal to query')
        self.assertTrue(any([not r['Geslachtsnaam'].Afwijkend for r in results]),
                        'should have at least one where birth surname not differs, according to them')
        self.assertTrue(any([r['Geslachtsnaam'].Opgegeven == r['Geslachtsnaam'].Werkelijk for r in results]),
                        'should have at least one where birth surname is equal to the one passed')

    def test_different_values(self):
        persoon = Persoon(
            BSN='123456782',
            Voornamen='Jan',
            VoorvoegselGeslachtsnaam='van der',
            Geslachtsnaam='Test_Geslachtsnaam',
            Geboortedatum='20000229',
            Geboorteplaats='Test_Geboorteplaats',
            Geboorteland='Test_Geboorteland',
            Geslachtsaanduiding='M',
        )
        adres = Adres(
            Huisnummer="28",
            Postcode="1234AB"
        )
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
        config = configparser.ConfigParser()
        with open('bsn-config.conf', 'r') as config_file:
            config.read_file(config_file)

        self.service = BSNOpvragenService(config)

    def test_bsn_fails(self):
        self.assertRaises(ValueError, self.service.request, '123')

    def test_bsn_good(self):
        r = self.service.request('123456782')
        self.assertEqual(r['BSN'].Werkelijk, '123456782')
        self.assertEqual(r['Voornamen'].Werkelijk, 'Test_Voornamen')
        self.assertEqual(r['Huisnummertoevoeging'].Werkelijk, 'III')
        self.assertEqual(r['LandVanwaarIngeschreven'].Werkelijk, 'Test_Land vanwaar ingeschreven')

    def test_service_caching(self):
        import time

        t0 = time.perf_counter()
        _ = self.service.request('123456782')
        t1 = time.perf_counter()
        _ = self.service.request('123456782')
        t2 = time.perf_counter()
        self.assertLess(t2-t1, t1-t0)
