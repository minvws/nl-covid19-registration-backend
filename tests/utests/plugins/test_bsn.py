# pylint: disable=invalid-name
import pytest

from app.harrie5.services.bsn.mock_services import BSNOpvragenMock

@pytest.fixture
def patch_mock_service(monkeypatch):
    monkeypatch.setattr('app.harrie5.plugins.bsn._BSN_SERVICE', BSNOpvragenMock())

##
# This fixture is needed to import transform after the patch_mock_service
# has been applied. Ugly work-around to patch a global variable
# in a to-be imported file.
##
@pytest.fixture
def validate():
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.bsn import validate
    return validate

@pytest.mark.usefixtures('patch_mock_service')
class TestBsn:

    # pylint: disable=redefined-outer-name
    def test_no_args(self, validate):
        """validate without arguments raises TypeError"""
        with pytest.raises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name
    def test_bsn_fail(self, validate):
        with pytest.raises(Exception):
            validate('123', 'Test_Geslachtsnaam', '2000')  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name
    def test_someone_else(self, validate):
        with pytest.raises(Exception):
            validate('123456782', 'Deze Niet', '2000')  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name
    def test_different_year(self, validate):
        with pytest.raises(Exception):
            validate('123456782', 'Test_Geslachtsnaam', '1980')  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name
    def test_close_by_name(self, validate):
        assert validate('123456782', 'Test_Geslachtsnamen', '2000', 'bsn')

    # pylint: disable=redefined-outer-name
    def test_good(self, validate):
        assert validate('123456782', 'Test_Geslachtsnaam', '2000', 'bsn')
