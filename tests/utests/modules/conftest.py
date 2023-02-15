import os
import tempfile

import pytest

import nacl
from nacl.encoding import Base64Encoder


@pytest.fixture(scope='module')
def eckey():
    return nacl.public.PrivateKey.generate()


# pylint: disable=redefined-outer-name
@pytest.fixture(scope='module')
def eckeyfile(eckey):
    keyfile = tempfile.NamedTemporaryFile(mode='w', delete=False)

    with keyfile as key_f:
        key_f.write(eckey.encode(encoder=Base64Encoder).decode())

    yield keyfile
    os.unlink(keyfile.name)


@pytest.fixture(scope='module')
def shared_key():
    return nacl.utils.random(nacl.secret.SecretBox.KEY_SIZE)


# pylint: disable=redefined-outer-name
@pytest.fixture(scope='module')
def shared_keyfile(shared_key):
    keyfile = tempfile.NamedTemporaryFile(mode='w', delete=False)

    with keyfile as key_f:
        key_f.write(shared_key.decode('utf-16'))

    yield keyfile
    os.unlink(keyfile.name)
