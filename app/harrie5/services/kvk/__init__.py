import re
from functools import lru_cache
from typing import Dict, Any, Union


from app.harrie5.services import AbstractSecureSOAPService

_DATASERVICE_WSDL = "kvkdataservice.wsdl"
_VALIDATION_REGEX = re.compile("[0-9]{8}")


class KvKOphalenInschrijvingService(AbstractSecureSOAPService):
    """
    Chamber of Commerce service to retrieve registration data.
    """

    def __init__(self):
        # signature = Signature("resources/cert/h5.test.brba.nl.key", "resources/cert/h5.test.brba.nl.cer")
        super().__init__("kvk", _DATASERVICE_WSDL)  # , signature)

    def init_service(self):
        self.service = self.client.service.ophalenInschrijving

    @lru_cache(maxsize=7)
    def retrieve(self, kvk: str) -> Union[Dict[str, Any], None]:
        """
        Retrieves the registered KvK information for the given kvk number. Or None if no registration can be found.
        """
        if not kvk:
            raise ValueError('no KvK number given')

        if _VALIDATION_REGEX.fullmatch(kvk) is None:
            raise ValueError('KvK number does not comply')

        _ophalen_request = self.factory.InschrijvingRequestType(
            klantreferentie='my-reference',
            kvkNummer=kvk,
            # rsin=None,
        )

        # TODO This is a stub for as long as we do not yet have the full KvK details to complete this service
        if kvk == "99999999":
            return None

        return dict(kvkNumber=kvk, message="Nog geen aanvullende informatie van de Kamer van Koophandel kunnen ophalen")
