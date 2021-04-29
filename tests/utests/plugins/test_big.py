
from app.harrie5.plugins.big import validate, transform, _EMPTY_DICT, validateargs, transformargs

def test_validate_too_short():
    assert validate('123') is False

def test_validate_non_numerics():
    assert validate('aap') is False

def test_validate_non_existing():
    assert validate('99999999999') is False

def test_big_transform():
    result = transform('89914839301')
    assert result['ArticleRegistration']['ArticleRegistrationExtApp'][0]['ArticleRegistrationNumber'] == '89914839301'
    assert result['BirthSurname'] == 'Schenkeveld'
    assert result['Gender'] == 'V'

def test_args():
    assert 'big_nummer' in validateargs()
    assert 'big_nummer' in transformargs()

def test_big_fails(caplog):
    num = '123456'
    res = transform(num)
    assert res == _EMPTY_DICT
    assert num in caplog.text
    assert "failed" in caplog.text

def test_big_not_exists(mocker, caplog):
    num = '123456'
    mocker.patch('app.harrie5.plugins.big._BIG_SERVICE.retrieve', return_value=None)
    res = transform(num)
    assert res == _EMPTY_DICT
    assert num in caplog.text
    assert "no big registration" in caplog.text
