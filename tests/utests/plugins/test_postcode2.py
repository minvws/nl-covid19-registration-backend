import pytest

from app.harrie5.utils.postcode2 import Postcode2Service

class Postcode2ServiceMock(Postcode2Service):

    # pylint: disable=super-init-not-called
    def __init__(self):
        self.locations = {}
        self.load_locations()

    def load_locations(self):
        self.locations = {
            'utrecht': [3941, 3940, 3939],
            'enschede': [7581, 7580, 7579, 7578],
            'amsterdam': [1062]
        }

# pylint: disable=unused-argument
def empty_init(self):
    pass

@pytest.fixture
def patch_mock_service(monkeypatch):
    monkeypatch.setattr('app.harrie5.utils.postcode2.Postcode2Service.__init__', empty_init)
    monkeypatch.setattr('app.harrie5.plugins.postcode2._service', Postcode2ServiceMock())

##
# This fixture is needed to import transform after the patch_mock_service
# has been applied. Ugly work-around to patch a global variable
# in a to-be imported file
##
@pytest.fixture
def transform():
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.postcode2 import transform
    return transform

@pytest.mark.usefixtures('patch_mock_service')
class TestPostcode2:

    # pylint: disable=redefined-outer-name
    def test_transform_existing(self, transform):
        assert transform("Utrecht")['postal_code_digits'] in [3941, 3940, 3939]

    # pylint: disable=redefined-outer-name
    def test_transform_single_postal_code(self, transform):
        assert transform("Amsterdam")['postal_code_digits'] == 1062

    # pylint: disable=redefined-outer-name
    def test_transform_ignore_capital(self, transform):
        assert transform("amsterdam")['postal_code_digits'] == 1062

    # pylint: disable=redefined-outer-name
    @pytest.mark.skip(reason='Not yet implemented: Fuzzy matching location names.')
    def test_transform_fuzzy_match_1(self, transform):
        assert transform("amtrdam")['postal_code_digits'] == 1062

    # pylint: disable=redefined-outer-name
    def test_transform_non_existing(self, transform):
        with pytest.raises(ValueError):
            assert transform("Leeuwarden")['postal_code_digits'] == 8912
