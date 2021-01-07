import re
from dataclasses import dataclass
from typing import Tuple, Union, List
from unidecode import unidecode

_DATUM_REGEXS = [
    re.compile('[12][0-9]{7}'),  # jjjjmmdd
    re.compile('[12][0-9]{5}00'),  # jjjjmm00
    re.compile('[12][0-9]{3}0000'),  # jjjj0000
    re.compile('0{8}')  # 00000000
    ]

_BSN_REGEX = re.compile('[0-9]{9}')
_VOORNAMEN_REGEX = re.compile('[a-zA-Z]+( [a-zA-Z]+)*')
_LETTER_REGEX = re.compile('[a-zA-Z]')
_ADELIJKE_TITEL_REGEX = re.compile('[a-zA-Z ]{0,10}')
_ALPHA_REGEX = re.compile("[a-zA-Z _.',]+")
_NUMBER_REGEX = re.compile('[0-9]+')
_ALPHA_NUMBER_REGEX = re.compile('[0-9A-Za-z ,.\'-]+')
_POSTCODE_REGEX = re.compile('[0-9]{4}[A-Z]{2}')


def validate_bsn(bsn: str) -> Tuple[bool, Union[str, None]]:
    if not bsn:
        return False, 'geen bsn opgegeven'
    if _BSN_REGEX.fullmatch(bsn) is None:
        return False, 'bsn voldoet niet aan format'

    tot = sum(
        [
            int(dec) * mul
            for dec, mul
            in zip(bsn, range(9, 1, -1))
        ]
    )
    # Add the last digit * -1
    tot += int(bsn[8])*-1
    # result should be divisible by eleven
    if tot % 11 != 0:
        return False, 'bsn voldoet niet aan 11-test'

    return True, None


@dataclass(frozen=True)
class Persoon:
    """
    The Persoon object, containing the attributes that can be passed into the verify / retrieve service
    """
    BSN: str = ''
    Voornamen: str = ''
    Voorletter: str = ''
    VoorvoegselGeslachtsnaam: str = ''
    Geslachtsnaam: str = ''
    Geboortedatum: str = ''
    Geboorteplaats: str = ''
    Geboorteland: str = ''
    Geslachtsaanduiding: str = ''

    def normalized(self):
        """
        Return a new Persoon with all diacritical characters replaced with ASCII versions of them
        """
        return Persoon(
            BSN=self.BSN,
            Voornamen=unidecode(self.Voornamen),
            Voorletter=unidecode(self.Voorletter),
            VoorvoegselGeslachtsnaam=unidecode(self.VoorvoegselGeslachtsnaam),
            Geslachtsnaam=unidecode(self.Geslachtsnaam),
            Geboortedatum=self.Geboortedatum,
            Geboorteplaats=unidecode(self.Geboorteplaats),
            Geboorteland=unidecode(self.Geboorteland),
            Geslachtsaanduiding=self.Geslachtsaanduiding
        )

    def validate(self) -> Tuple[bool, List[str]]:
        errors: List[str] = []

        ok, error = validate_bsn(self.BSN)
        if not ok:
            errors.append(error)

        p = self.normalized()

        if p.Voornamen:
            if len(p.Voornamen) > 200:
                errors.append('voornamen te lang')
            if _VOORNAMEN_REGEX.fullmatch(p.Voornamen) is None:
                errors.append('voornamen voldoen niet aan patroon')

        if p.Voorletter:
            if len(p.Voorletter) > 1:
                errors.append('voorletter mag maar 1 letter lang zijn')
            if _LETTER_REGEX.fullmatch(p.Voorletter) is None:
                errors.append('voorletters voldoet niet aan patroon')

        if p.VoorvoegselGeslachtsnaam:
            if len(p.VoorvoegselGeslachtsnaam) > 10:
                errors.append('voorvoegsel geslachtsnaam is te lang')
            if _ALPHA_REGEX.fullmatch(p.VoorvoegselGeslachtsnaam) is None:
                errors.append('voorvoegsel geslachtsnaam voldoet niet aan patroon')
            if not p.Geslachtsnaam:
                errors.append('voorvoegsel geslachtsnaam kan niet worden gegeven zonder geslachtsnaam')

        if p.Geslachtsnaam:
            if len(p.Geslachtsnaam) > 200:
                errors.append('geslachtsnaam te lang')
            if _ALPHA_REGEX.fullmatch(p.Geslachtsnaam) is None:
                errors.append('geslachtsnaam voldoet niet aan patroon')

        if p.Geboortedatum:
            if all(map(lambda r: r.fullmatch(p.Geboortedatum) is None, _DATUM_REGEXS)):
                errors.append('ongeldige geboortedatum')

        if p.Geboorteplaats:
            if len(p.Geboorteplaats) > 40:
                errors.append('geboorteplaats is te lang')
            if _ALPHA_REGEX.fullmatch(p.Geboorteplaats) is None:
                errors.append('geboorteplaats voldoet niet aan patroon')

        if p.Geboorteland:
            if len(p.Geboorteland) > 40:
                errors.append('geboorteland is te lang')
            if _ALPHA_REGEX.fullmatch(p.Geboorteland) is None:
                errors.append('geboorteland voldoet niet aan patroon')

        if p.Geslachtsaanduiding and p.Geslachtsaanduiding not in ['V', 'M', 'O']:
            errors.append('ongeldige geslachtsaanduiding')

        return len(errors) == 0, errors


@dataclass(frozen=True)
class Adres:
    """
    The Adres object, containing the attributes that can be passed into the verify / retrieve service.
    """
    GemeenteVanInschrijving: str = ''
    Straatnaam: str = ''
    Huisnummer: str = ''
    Huisletter: str = ''
    Huisnummertoevoeging: str = ''
    AanduidingBijHuisnummer: str = ''
    Postcode: str = ''

    def normalized(self):
        """
        Return a copy of this Adres with all text fields uni-decoded
        """
        return Adres(
            GemeenteVanInschrijving=unidecode(self.GemeenteVanInschrijving),
            Straatnaam=unidecode(self.Straatnaam),
            Huisnummer=self.Huisnummer,
            Huisletter=unidecode(self.Huisletter),
            Huisnummertoevoeging=unidecode(self.Huisnummertoevoeging),
            AanduidingBijHuisnummer=unidecode(self.AanduidingBijHuisnummer),
            Postcode=self.Postcode
        )

    def validate(self) -> Tuple[bool, List[str]]:
        errors: List[str] = []

        a = self.normalized()

        if a.GemeenteVanInschrijving:
            if len(a.GemeenteVanInschrijving) > 40:
                errors.append('gemeente van inschrijving is te lang')
            if _ALPHA_REGEX.fullmatch(a.GemeenteVanInschrijving) is None:
                errors.append('gemeente van inschrijving voldoet niet aan patroon')

        if a.Straatnaam:
            if len(a.Straatnaam) > 40:
                errors.append('straatnaam is te lang')
            if _ALPHA_NUMBER_REGEX.fullmatch(a.Straatnaam) is None:
                errors.append('straatnaam voldoet niet aan patroon')

        if a.Huisnummer:
            if len(a.Huisnummer) > 5:
                errors.append('huisnummer is te lang')
            if _NUMBER_REGEX.fullmatch(a.Huisnummer) is None:
                errors.append('huisnummer voldoet niet aan patroon')

        if a.Huisletter:
            if len(a.Huisletter) > 1:
                errors.append('huisletter is te lang')
            if _LETTER_REGEX.fullmatch(a.Huisletter) is None:
                errors.append('huisletter voldoet niet aan patroon')

        if a.Huisnummertoevoeging:
            if len(a.Huisnummertoevoeging) > 12:
                errors.append('huisnummer toevoeging is te lang')
            if _ALPHA_NUMBER_REGEX.fullmatch(a.Huisnummertoevoeging) is None:
                errors.append('huisnummer toevoeging voldoet niet aan patroon')

        if a.AanduidingBijHuisnummer:
            if len(a.AanduidingBijHuisnummer) > 2:
                errors.append('aanduiding bij huisnummer is te lang')
            if a.AanduidingBijHuisnummer not in ['by', 'to']:
                errors.append('aanduiding bij huisnummenr niet bij of to')

        if a.Postcode:
            if len(a.Postcode) > 6:
                errors.append('postcode is te lang')
            if _POSTCODE_REGEX.fullmatch(a.Postcode) is None:
                errors.append('postcode voldoet niet aan patroon')

        return len(errors) == 0, errors


@dataclass(frozen=True)
class Resultaat:
    """
    The result for an attribute as these are
    """
    Afwijkend: bool
    Opgegeven: str
    Werkelijk: str


@dataclass(frozen=True)
class Melding:
    """
    The error message that may have come up
    """
    Soort: str
    Code: str