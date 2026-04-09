import json
import time
from typing import Dict, Any, Union

from app.harrie5.services.kvk import KvKOphalenInschrijvingService


# pylint: disable=too-few-public-methods
class ServiceMock:
    def __init__(self, mock_path: str):
        super().__init__()
        self.mock_path = mock_path

    # pylint: disable=arguments-differ
    def mock_do_request(self, kvk_nummer: str) -> Union[Dict[str, Any], None]:
        time.sleep(0.2)

        try:
            with open(self.mock_path + "/kvk-" + kvk_nummer + ".json") as mock_file:
                data = json.load(mock_file)
                return dict(kvkNumber=kvk_nummer, json=data)
        except IOError:
            return None


class KvKOphalenInschrijvingServiceMock(KvKOphalenInschrijvingService):
    def __init__(self):
        super().__init__()
        self.mocker = ServiceMock('resources/test/')

    # pylint: disable=arguments-differ
    def do_request(self, kvk_nummer: str) -> Union[Dict[str, Any], None]:
        return self.mocker.mock_do_request(kvk_nummer)
