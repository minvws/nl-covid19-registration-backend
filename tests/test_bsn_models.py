import unittest

from app.harrie5.services.bsn.models import Persoon, Adres


class TestPersoonModel(unittest.TestCase):  # pylint: disable=too-many-public-methods
    def _validate_bad(self, persoon: Persoon):
        isok, errors = persoon.validate()
        self.assertFalse(isok, errors)

    def _validate_good(self, persoon: Persoon):
        isok, errors = persoon.validate()
        self.assertTrue(isok, errors)
        self.assertEqual(len(errors), 0)

    def test_normalize_is_copy(self):
        persoon = Persoon(
            BSN='123456782',
            Voornamen='Jan',
            Voorletter='J',
            VoorvoegselGeslachtsnaam='van der',
            Geslachtsnaam='Ploeg',
            Geboortedatum='19680717',
            Geboorteplaats='Station X',
            Geboorteland='Mars',
            Geslachtsaanduiding='O',
        )
        self.assertEqual(persoon, persoon.normalized())

    def test_normalize(self):
        persoon1 = Persoon(Voornamen='Dorôthée').normalized()
        persoon2 = Persoon(Voornamen='Dorothee')
        self.assertEqual(persoon1, persoon2)

    def test_bsn_empty(self):
        persoon = Persoon(BSN='')
        self._validate_bad(persoon)

    def test_bsn_length(self):
        persoon = Persoon(BSN='1234567890987654321')
        self._validate_bad(persoon)

    def test_bsn_not11(self):
        persoon = Persoon(BSN='123456789')
        self._validate_bad(persoon)

    def test_bsn_good(self):
        persoon = Persoon(BSN='123456782')
        self._validate_good(persoon)

    def test_voornamen(self):
        persoon = Persoon(BSN='123456782', Voornamen='deze.doet.het.niet123')
        self._validate_bad(persoon)

    def test_voornamen_diacriticals(self):
        persoon = Persoon(BSN='123456782', Voornamen='Dorôthée')
        self._validate_good(persoon)

    def test_voornamen_good(self):
        persoon = Persoon(BSN='123456782', Voornamen='Willem Cornelis')
        self._validate_good(persoon)

    def test_voorletter_length(self):
        persoon = Persoon(BSN='123456782', Voorletter='ABC')
        self._validate_bad(persoon)

    def test_voorletter_pattern(self):
        persoon = Persoon(BSN='123456782', Voorletter='9')
        self._validate_bad(persoon)

    def test_voorletter_good(self):
        persoon = Persoon(BSN='123456782', Voorletter='W')
        self._validate_good(persoon)

    def test_voorvoegsel_pattern(self):
        persoon = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='1 der', Geslachtsnaam='Poel')
        self._validate_bad(persoon)

    def test_voorvoegsel_restricted(self):
        persoon = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='van der')
        self._validate_bad(persoon)

    def test_voorvoegsel_good(self):
        persoon = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='van der', Geslachtsnaam='Poel')
        self._validate_good(persoon)

    def test_geslachtsnaam_pattern(self):
        persoon = Persoon(BSN='123456782', Geslachtsnaam='aap noot 123')
        self._validate_bad(persoon)

    def test_geslachtsnaam_length(self):
        persoon = Persoon(BSN='123456782', Geslachtsnaam='a' * 500)
        self._validate_bad(persoon)

    def test_geslachtsnaam_good(self):
        persoon = Persoon(BSN='123456782', Geslachtsnaam='Troelstra')
        self._validate_good(persoon)

    def test_geboortedatum_alpha(self):
        persoon = Persoon(BSN='123456782', Geboortedatum='1900AA12')
        self._validate_bad(persoon)

    def test_geboortedatum_length(self):
        persoon = Persoon(BSN='123456782', Geboortedatum='1000712')  # birth date of Julias Caesar
        self._validate_bad(persoon)

    def test_geboortedatum_good(self):
        persoon = Persoon(BSN='123456782', Geboortedatum='20030902')
        self._validate_good(persoon)

    def test_geboorteplaats_pattern(self):
        persoon = Persoon(BSN='123456782', Geboorteplaats='Jip en Janneke 123')
        self._validate_bad(persoon)

    def test_geboorteplaats_good(self):
        persoon = Persoon(BSN='123456782', Geboorteplaats='\'s Hertogenbosch')
        self._validate_good(persoon)

    def test_multiple_bad(self):
        persoon = Persoon(BSN='123456782', Geboortedatum='1000712', VoorvoegselGeslachtsnaam='van der')
        isok, errors = persoon.validate()
        self.assertFalse(isok, errors)
        self.assertEqual(len(errors), 2)


class TestAdresModel(unittest.TestCase):
    def _validate_bad(self, addr: Adres):
        isok, errors = addr.validate()
        self.assertFalse(isok, errors)

    def _validate_good(self, addr: Adres):
        isok, errors = addr.validate()
        self.assertTrue(isok, errors)
        self.assertEqual(len(errors), 0)

    def test_normalize_is_copy(self):
        addr = Adres(
            GemeenteVanInschrijving='Amsterdam',
            Straatnaam='Brederodestraat',
            Huisnummer='31',
            Huisletter='a',
            Huisnummertoevoeging='3hg',
            AanduidingBijHuisnummer='to',
            Postcode='1023AB',
        )
        self.assertEqual(addr, addr.normalized())

    def test_normalize(self):
        addr1 = Adres(GemeenteVanInschrijving='Triø').normalized()
        addr2 = Adres(GemeenteVanInschrijving='Trio')
        self.assertEqual(addr1, addr2)

    def test_gemeente_pattern(self):
        addr = Adres(GemeenteVanInschrijving='Appelscha 123')
        self._validate_bad(addr)

    def test_gemeente_good(self):
        addr = Adres(GemeenteVanInschrijving='Dr. Den Driel Stad')
        self._validate_good(addr)

    def test_straatnaam_length(self):
        addr = Adres(Straatnaam='A' * 42)
        self._validate_bad(addr)

    def test_straatnaam_good(self):
        addr = Adres(Straatnaam='1e Dr. Den Schinkelstraat')
        self._validate_good(addr)

    def test_huisnummer_pattern(self):
        addr = Adres(Huisnummer='aap')
        self._validate_bad(addr)

    def test_huisnummer_good(self):
        addr = Adres(Huisnummer='28')
        self._validate_good(addr)

    def test_huisletter_pattern(self):
        addr = Adres(Huisletter='1')
        self._validate_bad(addr)

    def test_huisletter_length(self):
        addr = Adres(Huisletter='rood')
        self._validate_bad(addr)

    def test_huisletter_good(self):
        addr = Adres(Huisletter='a')
        self._validate_good(addr)

    def test_huinummertoev_length(self):
        addr = Adres(Huisnummertoevoeging='in het groen groen groen groen knollen knollen land')
        self._validate_bad(addr)

    def test_huisnummertoev_good(self):
        addr = Adres(Huisnummertoevoeging='rood')
        self._validate_good(addr)

    def test_aanduiding_pattern(self):
        addr = Adres(AanduidingBijHuisnummer='in')
        self._validate_bad(addr)

    def test_aanduiding_good(self):
        addr = Adres(AanduidingBijHuisnummer='by')
        self._validate_good(addr)

    def test_postcode_pattern(self):
        addr = Adres(Postcode='12ABC')
        self._validate_bad(addr)

    def test_multiple_bad(self):
        addr = Adres(GemeenteVanInschrijving='Appelscha 123', Straatnaam='A' * 42)
        isok, errors = addr.validate()
        self.assertFalse(isok)
        self.assertEqual(len(errors), 2)

    def test_multiple_good(self):
        addr = Adres(
            GemeenteVanInschrijving='Amsterdam',
            Huisnummer='31',
            Straatnaam='Brederodestraat',
            Huisnummertoevoeging='3hg',
            Postcode='1012XZ',
        )
        self._validate_good(addr)
