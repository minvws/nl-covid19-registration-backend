import unittest

from app.harrie5.services.bsn.models import Persoon, Adres


class TestPersoonModel(unittest.TestCase):
    def _validate_bad(self, p: Persoon):
        ok, errors = p.validate()
        self.assertFalse(ok, errors)

    def _validate_good(self, p: Persoon):
        ok, errors = p.validate()
        self.assertTrue(ok, errors)
        self.assertEqual(len(errors), 0)

    def test_normalize_is_copy(self):
        p = Persoon(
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
        self.assertEqual(p, p.normalized())

    def test_normalize(self):
        p1 = Persoon(Voornamen='Dorôthée').normalized()
        p2 = Persoon(Voornamen='Dorothee')
        self.assertEqual(p1, p2)

    def test_bsn_empty(self):
        p = Persoon(BSN='')
        self._validate_bad(p)

    def test_bsn_length(self):
        p = Persoon(BSN='1234567890987654321')
        self._validate_bad(p)

    def test_bsn_not11(self):
        p = Persoon(BSN='123456789')
        self._validate_bad(p)

    def test_bsn_good(self):
        p = Persoon(BSN='123456782')
        self._validate_good(p)

    def test_voornamen(self):
        p = Persoon(BSN='123456782', Voornamen='deze.doet.het.niet123')
        self._validate_bad(p)

    def test_voornamen_diacriticals(self):
        p = Persoon(BSN='123456782', Voornamen='Dorôthée')
        self._validate_good(p)

    def test_voornamen_good(self):
        p = Persoon(BSN='123456782', Voornamen='Willem Cornelis')
        self._validate_good(p)

    def test_voorletter_length(self):
        p = Persoon(BSN='123456782', Voorletter='ABC')
        self._validate_bad(p)

    def test_voorletter_pattern(self):
        p = Persoon(BSN='123456782', Voorletter='9')
        self._validate_bad(p)

    def test_voorletter_good(self):
        p = Persoon(BSN='123456782', Voorletter='W')
        self._validate_good(p)

    def test_voorvoegsel_pattern(self):
        p = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='1 der', Geslachtsnaam='Poel')
        self._validate_bad(p)

    def test_voorvoegsel_restricted(self):
        p = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='van der')
        self._validate_bad(p)

    def test_voorvoegsel_good(self):
        p = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='van der', Geslachtsnaam='Poel')
        self._validate_good(p)

    def test_geslachtsnaam_pattern(self):
        p = Persoon(BSN='123456782', Geslachtsnaam='aap noot 123')
        self._validate_bad(p)

    def test_geslachtsnaam_length(self):
        p = Persoon(BSN='123456782', Geslachtsnaam='a' * 500)
        self._validate_bad(p)

    def test_geslachtsnaam_good(self):
        p = Persoon(BSN='123456782', Geslachtsnaam='Troelstra')
        self._validate_good(p)

    def test_geboortedatum_alpha(self):
        p = Persoon(BSN='123456782', Geboortedatum='1900AA12')
        self._validate_bad(p)

    def test_geboortedatum_length(self):
        p = Persoon(BSN='123456782', Geboortedatum='1000712')  # birth date of Julias Caesar
        self._validate_bad(p)

    def test_geboortedatum_good(self):
        p = Persoon(BSN='123456782', Geboortedatum='20030902')
        self._validate_good(p)

    def test_geboorteplaats_pattern(self):
        p = Persoon(BSN='123456782', Geboorteplaats='Jip en Janneke 123')
        self._validate_bad(p)

    def test_geboorteplaats_good(self):
        p = Persoon(BSN='123456782', Geboorteplaats='\'s Hertogenbosch')
        self._validate_good(p)

    def test_multiple_bad(self):
        p = Persoon(BSN='123456782', Geboortedatum='1000712', VoorvoegselGeslachtsnaam='van der')
        ok, errors = p.validate()
        self.assertFalse(ok, errors)
        self.assertEqual(len(errors), 2)


class TestAdresModel(unittest.TestCase):
    def _validate_bad(self, a: Adres):
        ok, errors = a.validate()
        self.assertFalse(ok, errors)

    def _validate_good(self, a: Adres):
        ok, errors = a.validate()
        self.assertTrue(ok, errors)
        self.assertEqual(len(errors), 0)

    def test_normalize_is_copy(self):
        a = Adres(
            GemeenteVanInschrijving='Amsterdam',
            Straatnaam='Brederodestraat',
            Huisnummer='31',
            Huisletter='a',
            Huisnummertoevoeging='3hg',
            AanduidingBijHuisnummer='to',
            Postcode='1023AB',
        )
        self.assertEqual(a, a.normalized())

    def test_normalize(self):
        a1 = Adres(GemeenteVanInschrijving='Triø').normalized()
        a2 = Adres(GemeenteVanInschrijving='Trio')
        self.assertEqual(a1, a2)

    def test_gemeente_pattern(self):
        a = Adres(GemeenteVanInschrijving='Appelscha 123')
        self._validate_bad(a)

    def test_gemeente_good(self):
        a = Adres(GemeenteVanInschrijving='Dr. Den Driel Stad')
        self._validate_good(a)

    def test_straatnaam_length(self):
        a = Adres(Straatnaam='A' * 42)
        self._validate_bad(a)

    def test_straatnaam_good(self):
        a = Adres(Straatnaam='1e Dr. Den Schinkelstraat')
        self._validate_good(a)

    def test_huisnummer_pattern(self):
        a = Adres(Huisnummer='aap')
        self._validate_bad(a)

    def test_huisnummer_good(self):
        a = Adres(Huisnummer='28')
        self._validate_good(a)

    def test_huisletter_pattern(self):
        a = Adres(Huisletter='1')
        self._validate_bad(a)

    def test_huisletter_length(self):
        a = Adres(Huisletter='rood')
        self._validate_bad(a)

    def test_huisletter_good(self):
        a = Adres(Huisletter='a')
        self._validate_good(a)

    def test_huinummertoev_length(self):
        a = Adres(Huisnummertoevoeging='in het groen groen groen groen knollen knollen land')
        self._validate_bad(a)

    def test_huisnummertoev_good(self):
        a = Adres(Huisnummertoevoeging='rood')
        self._validate_good(a)

    def test_aanduiding_pattern(self):
        a = Adres(AanduidingBijHuisnummer='in')
        self._validate_bad(a)

    def test_aanduiding_good(self):
        a = Adres(AanduidingBijHuisnummer='by')
        self._validate_good(a)

    def test_postcode_pattern(self):
        a = Adres(Postcode='12ABC')
        self._validate_bad(a)

    def test_multiple_bad(self):
        a = Adres(GemeenteVanInschrijving='Appelscha 123', Straatnaam='A' * 42)
        ok, errors = a.validate()
        self.assertFalse(ok)
        self.assertEqual(len(errors), 2)

    def test_multiple_good(self):
        a = Adres(
            GemeenteVanInschrijving='Amsterdam',
            Huisnummer='31',
            Straatnaam='Brederodestraat',
            Huisnummertoevoeging='3hg',
            Postcode='1012XZ',
        )
        self._validate_good(a)
