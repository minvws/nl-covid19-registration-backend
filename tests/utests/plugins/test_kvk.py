from unittest import TestCase
import pytest

from app.harrie5.config import config # pylint: disable=wrong-import-position

from app.harrie5.services.kvk.mock_services import KvKOphalenInschrijvingServiceMock

@pytest.fixture
def patch_mock_service(monkeypatch):
    monkeypatch.setattr('app.harrie5.plugins.kvk._KVK_SERVICE', KvKOphalenInschrijvingServiceMock())


##
# This fixture is needed to import transform after the patch_mock_service 
# has been applied. Ugly work-around to patch a global variable 
# in a to-be imported file.
##
@pytest.fixture
def transform():
    from app.harrie5.plugins.kvk import transform # pylint: disable=wrong-import-position
    return transform

@pytest.fixture
def validate():
    from app.harrie5.plugins.kvk import validate # pylint: disable=wrong-import-position
    return validate

@pytest.mark.usefixtures('patch_mock_service')
class TestKvK:    

    def test_validate_too_short(self, validate):
        assert not validate("123")

    def test_validate_non_numerics(self, validate):
        assert not validate("aap")

    def test_validate_non_existing(self, validate):
        assert not validate("99999999")

    def test_validate_existing(self, validate):
        assert not validate("99999999")

    def test_updating(self, transform):
        result = transform("90000552", {'kvk': True})   # pylint: disable=no-value-for-parameter
        assert "90000552" == result["kvkNumber"]
