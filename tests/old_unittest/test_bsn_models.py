import unittest

from app.harrie5.services.bsn.models import Persoon, Adres


# pylint: disable=R0904
class TestPersoonModel(unittest.TestCase):
    def _validate_bad(self, person: Persoon):
        valid, errors = person.validate()
        self.assertFalse(valid, errors)

    def _validate_good(self, person: Persoon):
        valid, errors = person.validate()
        self.assertTrue(valid, errors)
        self.assertEqual(len(errors), 0)

    def test_normalize_is_copy(self):
        person = Persoon(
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
        self.assertEqual(person, person.normalized())

    def test_normalize(self):
        person1 = Persoon(Voornamen='Dorôthée').normalized()
        person1 = Persoon(Voornamen='Dorothee')
        self.assertEqual(person1, person1)

    def test_bsn_empty(self):
        person = Persoon(BSN='')
        self._validate_bad(person)

    def test_bsn_length(self):
        person = Persoon(BSN='1234567890987654321')
        self._validate_bad(person)

    def test_bsn_not11(self):
        person = Persoon(BSN='123456789')
        self._validate_bad(person)

    def test_bsn_good(self):
        person = Persoon(BSN='123456782')
        self._validate_good(person)

    def test_voornamen(self):
        person = Persoon(BSN='123456782', Voornamen='deze.doet.het.niet123')
        self._validate_bad(person)

    def test_voornamen_diacriticals(self):
        person = Persoon(BSN='123456782', Voornamen='Dorôthée')
        self._validate_good(person)

    def test_voornamen_good(self):
        person = Persoon(BSN='123456782', Voornamen='Willem Cornelis')
        self._validate_good(person)

    def test_voorletter_length(self):
        person = Persoon(BSN='123456782', Voorletter='ABC')
        self._validate_bad(person)

    def test_voorletter_pattern(self):
        person = Persoon(BSN='123456782', Voorletter='9')
        self._validate_bad(person)

    def test_voorletter_good(self):
        person = Persoon(BSN='123456782', Voorletter='W')
        self._validate_good(person)

    def test_voorvoegsel_pattern(self):
        person = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='1 der', Geslachtsnaam='Poel')
        self._validate_bad(person)

    def test_voorvoegsel_restricted(self):
        person = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='van der')
        self._validate_bad(person)

    def test_voorvoegsel_good(self):
        person = Persoon(BSN='123456782', VoorvoegselGeslachtsnaam='van der', Geslachtsnaam='Poel')
        self._validate_good(person)

    def test_geslachtsnaam_pattern(self):
        person = Persoon(BSN='123456782', Geslachtsnaam='aap noot 123')
        self._validate_bad(person)

    def test_geslachtsnaam_length(self):
        person = Persoon(BSN='123456782', Geslachtsnaam='a' * 500)
        self._validate_bad(person)

    def test_geslachtsnaam_good(self):
        person = Persoon(BSN='123456782', Geslachtsnaam='Troelstra')
        self._validate_good(person)

    def test_geboortedatum_alpha(self):
        person = Persoon(BSN='123456782', Geboortedatum='1900AA12')
        self._validate_bad(person)

    def test_geboortedatum_length(self):
        person = Persoon(BSN='123456782', Geboortedatum='1000712')  # birth date of Julias Caesar
        self._validate_bad(person)

    def test_geboortedatum_good(self):
        person = Persoon(BSN='123456782', Geboortedatum='20030902')
        self._validate_good(person)

    def test_geboorteplaats_pattern(self):
        person = Persoon(BSN='123456782', Geboorteplaats='Jip en Janneke 123')
        self._validate_bad(person)

    def test_geboorteplaats_good(self):
        person = Persoon(BSN='123456782', Geboorteplaats='\'s Hertogenbosch')
        self._validate_good(person)

    def test_multiple_bad(self):
        person = Persoon(BSN='123456782', Geboortedatum='1000712', VoorvoegselGeslachtsnaam='van der')
        valid, errors = person.validate()
        self.assertFalse(valid, errors)
        self.assertEqual(len(errors), 2)


class TestAdresModel(unittest.TestCase):
    def _validate_bad(self, adress: Adres):
        valid, errors = adress.validate()
        self.assertFalse(valid, errors)

    def _validate_good(self, adress: Adres):
        valid, errors = adress.validate()
        self.assertTrue(valid, errors)
        self.assertEqual(len(errors), 0)

    def test_normalize_is_copy(self):
        adress = Adres(
            GemeenteVanInschrijving='Amsterdam',
            Straatnaam='Brederodestraat',
            Huisnummer='31',
            Huisletter='a',
            Huisnummertoevoeging='3hg',
            AanduidingBijHuisnummer='to',
            Postcode='1023AB',
        )
        self.assertEqual(adress, adress.normalized())

    def test_normalize(self):
        adress1 = Adres(GemeenteVanInschrijving='Triø').normalized()
        adress2 = Adres(GemeenteVanInschrijving='Trio')
        self.assertEqual(adress1, adress2)

    def test_gemeente_pattern(self):
        adress = Adres(GemeenteVanInschrijving='Appelscha 123')
        self._validate_bad(adress)

    def test_gemeente_good(self):
        adress = Adres(GemeenteVanInschrijving='Dr. Den Driel Stad')
        self._validate_good(adress)

    def test_straatnaam_length(self):
        adress = Adres(Straatnaam='A' * 42)
        self._validate_bad(adress)

    def test_straatnaam_good(self):
        adress = Adres(Straatnaam='1e Dr. Den Schinkelstraat')
        self._validate_good(adress)

    def test_huisnummer_pattern(self):
        adress = Adres(Huisnummer='aap')
        self._validate_bad(adress)

    def test_huisnummer_good(self):
        adress = Adres(Huisnummer='28')
        self._validate_good(adress)

    def test_huisletter_pattern(self):
        adress = Adres(Huisletter='1')
        self._validate_bad(adress)

    def test_huisletter_length(self):
        adress = Adres(Huisletter='rood')
        self._validate_bad(adress)

    def test_huisletter_good(self):
        adress = Adres(Huisletter='a')
        self._validate_good(adress)

    def test_huinummertoev_length(self):
        adress = Adres(Huisnummertoevoeging='in het groen groen groen groen knollen knollen land')
        self._validate_bad(adress)

    def test_huisnummertoev_good(self):
        adress = Adres(Huisnummertoevoeging='rood')
        self._validate_good(adress)

    def test_aanduiding_pattern(self):
        adress = Adres(AanduidingBijHuisnummer='in')
        self._validate_bad(adress)

    def test_aanduiding_good(self):
        adress = Adres(AanduidingBijHuisnummer='by')
        self._validate_good(adress)

    def test_postcode_pattern(self):
        adress = Adres(Postcode='12ABC')
        self._validate_bad(adress)

    def test_multiple_bad(self):
        adress = Adres(GemeenteVanInschrijving='Appelscha 123', Straatnaam='A' * 42)
        valid, errors = adress.validate()
        self.assertFalse(valid)
        self.assertEqual(len(errors), 2)

    def test_multiple_good(self):
        adress = Adres(
            GemeenteVanInschrijving='Amsterdam',
            Huisnummer='31',
            Straatnaam='Brederodestraat',
            Huisnummertoevoeging='3hg',
            Postcode='1012XZ',
        )
        self._validate_good(adress)
