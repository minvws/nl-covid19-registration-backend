from unittest.mock import patch
import pytest

from app.harrie5.plugins.get_big_number import transform


@pytest.fixture
def bsn_big_table():
    return {
        '1234567890': '89914839301',
        '9876543210': '89914839301',
    }


# pylint: disable=redefined-outer-name
def test_validate_too_short(bsn_big_table):
    bsn_too_short = '4353'
    with patch('app.harrie5.plugins.get_big_number.MEMORYTABLE', bsn_big_table):
        res = transform(bsn_too_short)
        assert res['big_nummer'] == ''


# pylint: disable=redefined-outer-name
def test_validate_non_numerics(bsn_big_table):
    bsn_non_numerics = '435A'
    with patch('app.harrie5.plugins.get_big_number.MEMORYTABLE', bsn_big_table):
        res = transform(bsn_non_numerics)
        assert res['big_nummer'] == ''


# pylint: disable=redefined-outer-name
def test_validate_non_existing(bsn_big_table):
    bsn_non_existing = '567894321'
    with patch('app.harrie5.plugins.get_big_number.MEMORYTABLE', bsn_big_table):
        res = transform(bsn_non_existing)
        assert res['big_nummer'] == ''


# pylint: disable=redefined-outer-name
def test_bsn_to_big_number_transform(bsn_big_table):
    fake_bsn = list(bsn_big_table.keys())[0]
    actual_big = bsn_big_table[fake_bsn]

    with patch('app.harrie5.plugins.get_big_number.MEMORYTABLE', bsn_big_table):
        res = transform(fake_bsn)
        assert res['big_nummer'] == actual_big
