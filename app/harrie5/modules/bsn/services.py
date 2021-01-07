import os
import configparser
from abc import ABC
from typing import Tuple, Union, List, Dict
from functools import lru_cache

from requests import Session
from zeep import Client
from zeep.transports import Transport
from zeep.xsd import ComplexType, AnySimpleType

from app.harrie5.modules.bsn.models import Persoon, Adres, Resultaat, Melding, validate_bsn

_CERT_DIRECTORY = os.path.join('resources', 'cert')

_WSDL_DIRECTORY = 'resources/wsdl'
_OPVRAGENVERIFIEREN_WSDL = 'opvragenverifieren.wsdl'
_OPVRAGENPERSOONSGEGEVENS_WSDL = 'opvragenpersoonsgegevens.wsdl'

_ZOEKPADEN = [
    ['Persoon.BSN', 'Persoon.Geboortedatum', 'Persoon.Geslachtsaanduiding', 'Adres.Huisnummer', 'Adres.Postcode'],
    ['Persoon.BSN', 'Persoon.Geslachtsnaam', 'Persoon.Geboortedatum', 'Persoon.Geslachtsaanduiding']
]

_NAMESPACE = 'ns0'


def _has_all_in_paths(paths: List[str], vraag: ComplexType) -> bool:
    for path in paths:
        v = vraag
        branches = path.split('.')
        for branch in branches:
            if branch not in v:
                return False
            v = v[branch]
            if v is None or v == '':
                return False
    return True


def _check_zoekpaden(vraag: ComplexType) -> bool:
    for zp in _ZOEKPADEN:
        if _has_all_in_paths(zp, vraag):
            return True
    return False


def _extract_afwijkingen(vraag: Union[ComplexType, None], antwoord: Union[ComplexType, None]) \
        -> List[Tuple[str, Resultaat]]:
    result: List[Tuple[str, Resultaat]] = []
    if antwoord is None:
        if vraag is None:
            return result

        for attr in vraag:
            result.append((attr, Resultaat(
                Afwijkend=True,
                Opgegeven=vraag[attr],
                Werkelijk=''
            )))
        return result

    for attr in antwoord:
        opgegeven = vraag[attr] if vraag is not None and attr in vraag else ''

        if antwoord[attr] is None:
            result.append((attr, Resultaat(
                Afwijkend=True,
                Opgegeven=opgegeven,
                Werkelijk=None
            )))
            continue
        if antwoord[attr] == '':
            result.append((attr, Resultaat(
                Afwijkend=opgegeven == '',
                Opgegeven=opgegeven,
                Werkelijk=''
            )))
            continue
        if 'Afwijkend' not in antwoord[attr]:
            result.append((attr, Resultaat(
                Afwijkend=opgegeven != antwoord[attr],
                Opgegeven=opgegeven,
                Werkelijk=antwoord[attr]
            )))
            continue
        result.append((attr, Resultaat(
            Afwijkend=antwoord[attr]['Afwijkend'],
            Opgegeven=opgegeven,
            Werkelijk=antwoord[attr]['_value_1']
        )))
    return result


def _check_error_messages(response: ComplexType) -> None:
    if response.Resultaat == 'G':
        return

    messages: List[Melding] = []
    for melding in response.Melding:
        messages.append(Melding(
            Soort=melding.Soort,
            Code=melding.Code
        ))
    raise ValueError(';'.join([repr(m) for m in messages]))


class InvalidSearchPathException(Exception):

    def __init__(self, obj: ComplexType):
        used = [
            key
            for branch in obj
            if obj[branch] is not None

            for key in obj[branch]
            if obj[branch][key] is not None and obj[branch][key] != ''
        ]
        msg = f'cannot use search path consisting of {"+".join(used)} only'
        super().__init__(msg)


class BSNInterface(ABC):

    def __init__(self, config: configparser.ConfigParser):
        super().__init__()

        # cert & key must be combined; and according to the documentation at
        # "https://requests.readthedocs.io/en/master/user/advanced/" cannot be encrypted (docs: "Warning
        # The private key to your local certificate must be unencrypted. Currently, Requests does not support using
        # encrypted keys.").
        self.cert = config['bsn']['cert']
        self.wsdl = f'{_WSDL_DIRECTORY}/{config["bsn"]["wsdl_environment"]}/'

        self.session = Session()
        self.session.cert = os.path.join(_CERT_DIRECTORY, self.cert)

        self.transport = Transport(session=self.session)

        self.client = None
        self.factory = None
        self.service = None

    def call_api(self, message: Union[ComplexType, AnySimpleType]):
        return self.service(message)


class BSNOpvragenVerifierenService(BSNInterface):
    """
    BSN Service to validate and retrieve person details.
    """

    def __init__(self, config: configparser.ConfigParser):
        """
        config: a configparser.ConfigParser containing the BSN details required.
        """
        super().__init__(config)

        self.client = Client(wsdl=self.wsdl+_OPVRAGENVERIFIEREN_WSDL, transport=self.transport)
        self.service = self.client.service.OpvragenVerifieren
        self.factory = self.client.type_factory(_NAMESPACE)

    @lru_cache(maxsize=7)
    def test(self, persoon: Persoon, adres: Union[Adres, None] = None) -> Dict[str, Resultaat]:
        """
        Makes a validation and retrieve API call for the given person and (potential) address.

        persoon: a models.Persoon containing the required personal details
        adres: if given, should contain the required adres fields

        Returns a bool and a dictionary of models.Resultaat values. The bool indicates if any of the given persoon or
        adres attributes where different than the ones registered at BVBSN. The resultaat values indicate the original
        value (or '' if not given) and the actual value. They also indicate if the actual value differs from the
        requested value.
        """

        ok, errors = persoon.validate()
        if adres is not None:
            adres_ok, adres_errors = adres.validate()
            ok = ok and adres_ok
            errors.extend(adres_errors)
        if not ok:
            raise ValueError(';'.join(errors))

        persoon_vraag = self.factory.VraagTypePersoon(
            BSN=persoon.BSN,
            Voornamen=persoon.Voornamen,
            Voorletter=persoon.Voorletter,
            VoorvoegselGeslachtsnaam=persoon.VoorvoegselGeslachtsnaam,
            Geslachtsnaam=persoon.Geslachtsnaam,
            Geboortedatum=persoon.Geboortedatum,
            Geboorteplaats=persoon.Geboorteplaats,
            Geboorteland=persoon.Geboorteland,
            Geslachtsaanduiding=persoon.Geslachtsaanduiding
        )
        adres_vraag = self.factory.VraagTypeAdres(
            GemeenteVanInschrijving=adres.GemeenteVanInschrijving,
            Straatnaam=adres.Straatnaam,
            Huisnummer=adres.Huisnummer,
            Huisletter=adres.Huisletter,
            Huisnummertoevoeging=adres.Huisnummertoevoeging,
            AanduidingBijHuisnummer=adres.AanduidingBijHuisnummer,
            Postcode=adres.Postcode
        ) if adres is not None else None

        vraag = self.factory.OpvragenVerifierenVraagType(
            Persoon=persoon_vraag,
            Adres=adres_vraag
        )
        if not _check_zoekpaden(vraag):
            raise InvalidSearchPathException(vraag)

        message = self.factory.OpvragenVerifierenVraagBericht(Vraag=vraag)
        result = self.call_api(message)
        _check_error_messages(result)

        afwijkingen_persoon = _extract_afwijkingen(persoon_vraag, result.Antwoord.Persoon)
        afwijkingen_adres = _extract_afwijkingen(adres_vraag, result.Antwoord.Adres)
        afwijkingen = dict([*afwijkingen_persoon, *afwijkingen_adres])
        return afwijkingen


class BSNOpvragenService(BSNInterface):

    def __init__(self, config: configparser.ConfigParser):
        """
        config: a configparser.ConfigParser containing the BSN details required.
        """
        super().__init__(config)
        self.client = Client(wsdl=self.wsdl+_OPVRAGENPERSOONSGEGEVENS_WSDL, transport=self.transport)
        self.service = self.client.service.OpvragenPersoonsgegevens
        self.factory = self.client.type_factory(_NAMESPACE)

    @lru_cache(maxsize=7)
    def request(self, bsn: str) -> Dict[str, Resultaat]:
        ok, error = validate_bsn(bsn)
        if not ok:
            raise ValueError(error)

        message = self.factory.OpvragenPersoonsgegevensVraagBericht(
            Vraag=self.factory.OpvragenPersoonsgegevensVraagType(
                BSN=bsn
            )
        )
        result = self.call_api(message)
        _check_error_messages(result)

        results = [t for branch in result.Antwoord for t in _extract_afwijkingen(None, result.Antwoord[branch])]
        return dict(results)


if __name__ == "__main__":
    import pprint
    pp = pprint.PrettyPrinter(indent=4)

    config = configparser.ConfigParser()
    with open('bsn-config.conf', 'r') as config_file:
        config.read_file(config_file)

    service = BSNOpvragenVerifierenService(config)
    p = Persoon(BSN='123456782', Geslachtsnaam='Asperen', Geboortedatum='20010000')
    #
    # persoon = Persoon(
    #     BSN='123456782',
    #     # Voornamen='Jan',
    #     Voorletter='J',
    #     VoorvoegselGeslachtsnaam='van der',
    #     Geslachtsnaam='Test_Geslachtsnaam',
    #     Geboortedatum='20000229',
    #     Geboorteplaats='Test_Geboorteplaats',
    #     Geboorteland='Test_Geboorteland',
    #     Geslachtsaanduiding='M',
    # )
    # adres = Adres(
    #     Huisnummer="28",
    #     Postcode="1234AB"
    # )
    #
    afwijkend, resultaat = service.test(p)
    pp.pprint(afwijkend)
    pp.pprint(resultaat)

    # service = BSNOpvragenService(config)
    # resultaat = service.request('123456782')
    # pp.pprint(resultaat)
