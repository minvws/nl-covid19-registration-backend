import pytest

from app.harrie5.utils.format import bsn, year_of_birth


def test_bsn_bytes():
    bsn_str = "123456789"
    byt = bsn_str.encode()
    assert bsn(byt) == bsn_str


def test_bsn_int():
    assert bsn(123456789) == "123456789"


@pytest.mark.skip("The format modules only support utf8 encoded bytes")
def test_bsn_bytes_int():
    byt = (123456789).to_bytes(4, byteorder='big')
    assert bsn(byt) == "123456789"


def test_bsn_too_long():
    with pytest.raises(TypeError):
        bsn("120310931024012401")


def test_bsn_non_numeric():
    bsn("abcdefghi")


def test_bsn_short():
    assert bsn("1") == "000000001"
    assert bsn("12") == "000000012"
    assert bsn("123") == "000000123"
    assert bsn("1234") == "000001234"
    assert bsn("12345") == "000012345"
    assert bsn("123456") == "000123456"
    assert bsn("1234567") == "001234567"
    assert bsn("12345678") == "012345678"
    assert bsn("123456789") == "123456789"


def test_yob_bytes():
    yob_str = "2020"
    byt = yob_str.encode()
    assert year_of_birth(byt) == yob_str


def test_yob_int():
    assert year_of_birth(2020) == "2020"


@pytest.mark.skip("The format modules only support utf8 encoded bytes")
def test_yob_bytes_int():
    byt = (2020).to_bytes(2, byteorder='big')
    assert year_of_birth(byt) == "2020"


def test_yob_too_short():
    with pytest.raises(TypeError):
        year_of_birth("1")
        year_of_birth("12")
        year_of_birth("123")


def test_yob_longer():
    assert year_of_birth("20200182318731273012031") == "2020"
