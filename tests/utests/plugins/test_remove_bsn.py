from app.harrie5.plugins.remove_bsn import transformargs, transform


def test_args():
    assert "bsn" in transformargs()


def test_transform():
    res = transform("somedata")
    assert res["bsn"] is None
