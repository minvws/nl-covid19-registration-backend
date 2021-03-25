import json
import time
from typing import Dict, Any, Union

from app.harrie5.services.kvk import KvKOphalenInschrijvingService

class ServiceMock:
    def __init__(self, mock_path: str):
        super().__init__()
        self.mock_path = mock_path

    def mock_do_request(self, kvkNummer: str) -> Union[Dict[str, Any], None]:
        time.sleep(0.2)

        try:
            with open(self.mock_path + "/kvk-" + kvkNummer + ".json" ) as mock_file:
                data = json.load(mock_file)
                return dict(kvkNumber=kvkNummer, json=data)
        except IOError:
            return None

class KvKOphalenInschrijvingServiceMock(KvKOphalenInschrijvingService):
    def __init__(self):
        super().__init__()
        self.mocker = ServiceMock('resources/test/')

    def do_request(self, kvkNummer: str) -> Union[Dict[str, Any], None]:
        return self.mocker.mock_do_request(kvkNummer)
