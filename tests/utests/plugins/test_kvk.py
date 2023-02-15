import pytest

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
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.kvk import transform

    return transform


@pytest.fixture
def validate():
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.kvk import validate

    return validate


@pytest.mark.usefixtures('patch_mock_service')
class TestKvK:

    # pylint: disable=redefined-outer-name
    def test_validate_too_short(self, validate):
        assert not validate("123")

    # pylint: disable=redefined-outer-name
    def test_validate_non_numerics(self, validate):
        assert not validate("aap")

    # pylint: disable=redefined-outer-name
    def test_validate_non_existing(self, validate):
        assert not validate("99999999")

    # pylint: disable=redefined-outer-name
    def test_validate_existing(self, validate):
        assert not validate("99999999")

    # pylint: disable=redefined-outer-name
    def test_updating(self, transform):
        result = transform("90000552", {'kvk': True})  # pylint: disable=no-value-for-parameter
        assert result["kvkNumber"] == "90000552"
