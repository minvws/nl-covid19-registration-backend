from dataclasses import asdict
import pytest


from app.harrie5.services.bsn.mock_services import BSNOpvragenMock


@pytest.fixture
def patch_mock_service(monkeypatch):
    monkeypatch.setattr('app.harrie5.plugins.bsn_transform._BSN_SERVICE', BSNOpvragenMock())


##
# This fixture is needed to import transform after the patch_mock_service
# has been applied. Ugly work-around to patch a global variable
# in a to-be imported file.
##
@pytest.fixture
def transform():
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.bsn_transform import transform

    return transform


@pytest.fixture
def _EMPTY_RECORD():  # pylint: disable=invalid-name
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.bsn_transform import _EMPTY_RECORD

    return _EMPTY_RECORD


@pytest.fixture
def ReturnRecord():  # pylint: disable=invalid-name
    # pylint: disable=redefined-outer-name, import-outside-toplevel
    from app.harrie5.plugins.bsn_transform import ReturnRecord

    return ReturnRecord


@pytest.mark.usefixtures('patch_mock_service')
class TestBsnTransform:

    # pylint: disable=redefined-outer-name
    def test_no_args(self, transform):
        with pytest.raises(TypeError):
            transform()  # pylint: disable=no-value-for-parameter

    # pylint: disable=redefined-outer-name, invalid-name
    def test_bsn_fail(self, _EMPTY_RECORD, transform):
        assert asdict(_EMPTY_RECORD) == transform(
            '123', {'bsn': True}, type_of_identification='bsn', year_of_birth=2000
        )

    # pylint: disable=redefined-outer-name
    def test_good(self, transform, ReturnRecord):
        totest = transform('123456782', {'bsn': True}, type_of_identification='bsn', year_of_birth=2000)
        assert (
            asdict(
                ReturnRecord(
                    gender='m',
                    year_of_birth=2000,
                    date_of_birth='2000-02-29',
                    postal_code_digits=1234,
                    city='Test_Woonplaatsnaam',
                    region='Test_Gemeente van inschrijving',
                    firstname='Test_Voornamen',
                    infix='van der',
                    surname='Test_Geslachtsnaam',
                )
            )
            == totest
        )
