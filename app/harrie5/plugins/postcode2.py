from unittest import TestCase

from dataclasses import dataclass, asdict
from app.harrie5.utils.postcode2 import Postcode2Service
from app.harrie5.config import config

_service = Postcode2Service()

def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['location']

@dataclass(frozen=True)
class ReturnRecord:
    postcode2: str

_EMPTY_RECORD = ReturnRecord(None)
_EMPTY_DICT = asdict(_EMPTY_RECORD)

def transform(location: str):
    postcode2 = _service.location_to_postcode2(location)
    return asdict(
        ReturnRecord(
            postcode2,
        )
    )

class Postcode2Test(TestCase):
    """Unittests
    Included in the plugin file to keep plugins compact
    """

    def setUp(self) -> None:
        with open('harrie5.conf', 'r') as conf:
            config.read_file(conf)
