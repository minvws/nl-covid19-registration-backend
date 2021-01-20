import json
import time
from typing import List, Union

from zeep.xsd import ComplexType, AnySimpleType

from app.harrie5.services.bsn import BSNOpvragenVerifierenService, BSNOpvragenService


def _build_complex_object(wsdl_type: Union[AnySimpleType, ComplexType], o: any) -> Union[List, ComplexType, None]:
    if o is None:
        return None

    if isinstance(wsdl_type, AnySimpleType):
        return wsdl_type(o)

    if isinstance(o, list):
        return [_build_complex_object(wsdl_type, oo) for oo in o]

    complex_object = wsdl_type()
    for i in range(len(wsdl_type.elements)):
        element_name, element = wsdl_type.elements[i]
        next_branch = o[element_name] if isinstance(o, dict) else o[i]
        complex_object[element_name] = _build_complex_object(element.type, next_branch)
    return complex_object


class ServiceMock:
    def __init__(self, mock_file_path: str, mock_type: ComplexType):
        super(ServiceMock, self).__init__()
        with open(mock_file_path) as f:
            self.mock_response = _build_complex_object(mock_type, json.load(f))

    def mock_call_api(self) -> ComplexType:
        time.sleep(0.2)
        return self.mock_response


class BSNOpvragenVerifierenMock(BSNOpvragenVerifierenService):
    def __init__(self):
        super().__init__()
        self.mocker = ServiceMock(
            'resources/test/bsn-opvragenverifieren.json',
            self.factory.OpvragenVerifierenAntwoordBericht,
        )

    def call_api(self, message: Union[ComplexType, AnySimpleType]):
        return self.mocker.mock_call_api()


class BSNOpvragenMock(BSNOpvragenService):
    def __init__(self):
        super(BSNOpvragenMock, self).__init__()
        self.mocker = ServiceMock(
            'resources/test/bsn-opvragen.json', self.factory.OpvragenPersoonsgegevensAntwoordBericht
        )

    def call_api(self, message: Union[ComplexType, AnySimpleType]):
        return self.mocker.mock_call_api()
