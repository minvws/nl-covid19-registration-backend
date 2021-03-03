from typing import Union
from abc import ABC, abstractmethod

from requests import Session

from zeep import Client
from zeep.transports import Transport
from zeep.xsd import ComplexType, AnySimpleType
from zeep.wsse.signature import Signature

from app.harrie5.config import config


_WSDL_DIRECTORY = 'resources/wsdl'
_NAMESPACE = 'ns0'


class AbstractService(ABC):
    def __init__(self, config_section: str):  # pylint: disable=unused-argument
        super().__init__()

    @abstractmethod
    def init_client(self):
        pass

    @abstractmethod
    def init_service(self):
        pass

    @abstractmethod
    def call_api(self, message: Union[ComplexType, AnySimpleType]):
        pass


class AbstractSOAPService(AbstractService, ABC):
    def __init__(self, config_section: str, wsdl_file: str):
        super().__init__(config_section)

        self.wsdl = f'{_WSDL_DIRECTORY}/{config[config_section]["wsdl_environment"]}/{wsdl_file}'

        self.session = Session()
        self.transport = Transport(session=self.session)

        self.client = None
        self.factory = None
        self.init_client()
        self.factory = self.client.type_factory(_NAMESPACE)

        self.service = None
        self.init_service()

    def init_client(self):
        self.client = Client(wsdl=self.wsdl, transport=self.transport)

    def call_api(self, message: Union[ComplexType, AnySimpleType]):
        if callable(self.service):
            return self.service(message)  # pylint: disable=not-callable
        raise Exception("Service is not available")


class AbstractSecureSOAPService(AbstractSOAPService, ABC):
    def __init__(self, config_section: str, wsdl_file: str, signature: Signature = None):
        # cert & key must be combined; and according to the documentation at
        # "https://requests.readthedocs.io/en/master/user/advanced/" cannot be encrypted (docs: "Warning
        # The private key to your local certificate must be unencrypted. Currently, Requests does not support using
        # encrypted keys.").
        self.cert = config[config_section]['cert']
        self.signature = signature

        super().__init__(config_section, wsdl_file)
        self.session.cert = self.cert

    def init_client(self):
        self.client = Client(wsdl=self.wsdl, transport=self.transport, wsse=self.signature)
