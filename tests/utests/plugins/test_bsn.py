# pylint: disable=invalid-name
import pytest

from app.harrie5.services.bsn.mock_services import BSNOpvragenMock
from app.harrie5.plugins.bsn import validate, validateargs
from app.harrie5.exceptions.nosyncexception import NoSyncException

@pytest.fixture
def patch_bsn_service(mocker):
    mocker.patch('app.harrie5.plugins.bsn._BSN_SERVICE', BSNOpvragenMock())

@pytest.mark.usefixtures('patch_bsn_service')
class TestBsn:

    def test_no_args(self):
        """validate without arguments raises TypeError"""
        with pytest.raises(TypeError):
            validate()  # pylint: disable=no-value-for-parameter

    def test_bsn_fail(self):
        with pytest.raises(Exception):
            validate('123', 'Test_Geslachtsnaam', '2000')  # pylint: disable=no-value-for-parameter

    def test_someone_else(self):
        with pytest.raises(Exception):
            validate('123456782', 'Deze Niet', '2000')  # pylint: disable=no-value-for-parameter

    def test_different_year(self):
        with pytest.raises(Exception):
            validate('123456782', 'Test_Geslachtsnaam', '1980')  # pylint: disable=no-value-for-parameter

    def test_close_by_name(self):
        assert validate('123456782', 'Test_Geslachtsnamen', '2000', 'bsn')

    def test_good(self):
        assert validate('123456782', 'Test_Geslachtsnaam', '2000', 'bsn')

    def test_not_bsn_type(self):
        assert validate('123456782', 'Test_Geslachtsnaam', '2000', 'somethingthatisnotbsn') is False

    def test_no_bsn(self):
        with pytest.raises(Exception):
            validate(None, 'Test_Geslachtsnaam', '2000', 'bsn')

    def test_no_yob(self):
        with pytest.raises(Exception):
            validate('123456782', 'Test_Geslachtsnaam', None, 'bsn')

    def test_no_surname(self):
        with pytest.raises(Exception):
            validate('123456782', None, '2000', 'bsn')

def test_validate_args():
    args = validateargs()
    assert "bsn" in args
    assert "type" in args
    assert "surname" in args
    assert "date_of_birth" in args

def test_failed_request(mocker):
    def fun(_):
        raise NoSyncException
    mocker.patch('app.harrie5.plugins.bsn._BSN_SERVICE.request', fun)
    with pytest.raises(NoSyncException) as ex:
        validate('123456782', 'Test_Geslachtsnaam', '2000', 'bsn')
        assert isinstance(ex, NoSyncException)
