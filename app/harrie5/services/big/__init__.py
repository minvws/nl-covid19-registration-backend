import re
import logging
from collections import OrderedDict
from decimal import Decimal
from datetime import datetime
from functools import lru_cache
from typing import Dict, Any, Union

from zeep.xsd.valueobjects import CompoundValue

from app.harrie5.services import AbstractSOAPService

_BIGREGISTER_WSDL = "bigregister.wsdl"
_VALIDATION_REGEX = re.compile("[0-9]{11}")
_EMPTY_DICT = dict()


# Our own implementation of the helper function, to make sure that Decimals and datetimes get output in string
# format, so they can easily be turned into JSON
def _serialize_object(obj, target_cls=OrderedDict):
    """Serialize zeep objects to native python data structures"""
    if isinstance(obj, list):
        return [_serialize_object(sub, target_cls) for sub in obj]

    if isinstance(obj, (dict, CompoundValue)):
        result = target_cls()
        for key in obj:
            result[key] = _serialize_object(obj[key], target_cls)
        return result

    if isinstance(obj, (Decimal, datetime)):
        return str(obj)

    return obj


class BIGOphalenService(AbstractSOAPService):
    def __init__(self):
        super().__init__("big", _BIGREGISTER_WSDL)

    def init_service(self):
        self.service = self.client.service.ListHcpApprox4

    @lru_cache(maxsize=7)
    def retrieve(self, big: str) -> Union[Dict[str, Any], None]:
        if not big:
            raise ValueError("no BIG number given")

        if _VALIDATION_REGEX.fullmatch(big) is None:
            raise ValueError("BIG number does not comply")

        if big == "99999999999":
            return None

        request = self.factory.ListHcpApproxRequest(
            WebSite="Ribiz",
            RegistrationNumber=big,
        )
        try:
            result = self.call_api(request)
        except Exception:  # pylint: disable=broad-except
            logging.error("failed retrieving BIG registration for number %s", big)
            return _EMPTY_DICT

        if result is None:
            return None
        if len(result) > 1:
            logging.warning("received %s results for BIG registration number %s, using first", len(result), big)

        return _serialize_object(result[0])
