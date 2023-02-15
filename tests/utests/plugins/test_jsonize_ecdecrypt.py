import json

from app.harrie5.plugins.jsonize_ecdecrypt import transformargs, transform


def test_args():
    assert "ec_decrypted" in transformargs()


def test_transform():
    data = {
        "test": "test",
    }
    dumped = json.dumps(data)
    res = transform(data)
    assert dumped == res['jsonblob']
