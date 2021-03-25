import re
from functools import lru_cache
from typing import Dict, Any, Union
import requests

_DATASERVICE_URL = "http://127.0.0.1:8421"
_VALIDATION_REGEX = re.compile("[0-9]{8}")


class KvKOphalenInschrijvingService:
    """
    Chamber of Commerce service to retrieve registration data.
    """

    def __init__(self):
        super().__init__()

    @lru_cache(maxsize=7)
    def retrieve(self, kvk: str) -> Union[Dict[str, Any], None]:
        """
        Retrieves the registered KvK information for the given kvk number. Or None if no registration can be found.
        """
        if not kvk:
            raise ValueError('no KvK number given')

        if _VALIDATION_REGEX.fullmatch(kvk) is None:
            raise ValueError('KvK number does not comply')

        try:
            out = self.do_request(kvk)
        except Exception:
            raise ValueError('KvK service returned an error')

        return out

    def do_request(self, kvk: str) -> Union[Dict[str, Any], None]:
        resp = requests.get(_DATASERVICE_URL + "/query/" + kvk)

        # Error while fetching data from URL
        if resp.status_code != 200:
            return None

        return dict(kvkNumber=kvk, json=resp.json())
