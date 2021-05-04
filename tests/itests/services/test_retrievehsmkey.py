from codecs import encode
from os import urandom
from subprocess import call  # nosec: import-subprocess
from pkcs11.exceptions import NoSuchToken

import pytest
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey, get_key_id_from_private_key
from app.harrie5.services.hsm.hardware_security_module import CannotDecryptException

@pytest.fixture()
def randkey():
    randkey = encode(urandom(32), 'base64').strip().decode('ASCII')
    return randkey

@pytest.fixture()
def rhk(randkey):
    call(["python", "-m", "tools.create_hsm_key", randkey])  # nosec: subprocess_without_shell_equals_true
    hkey = RetrieveHSMKey()
    yield hkey
    call(["python", "-m", "tools.delete_hsm_key", randkey])  # nosec: subprocess_without_shell_equals_true


def test_rawkey_from_nonexist_file(rhk):
    filename = ""
    with pytest.raises(Exception):
        rhk.rawkey_from_file(filename)

def test_rawkey_no_params(rhk):
    with pytest.raises(Exception):
        rhk.retrieve_rawkey()

def test_rawkey_keyid_nonexistent(rhk):
    with pytest.raises(CannotDecryptException) as error:
        rhk.retrieve_rawkey(key_id='hi')

    # We want to be sure this exception was caused by NoSuchToken
    # (it could not find the key with key_id 'hi') rather then some other reason
    # TODO: We need another way of handling errors originating from the harrycryptoserver
    assert str(error._excinfo[1]).startswith("NoSuchToken(")

def test_retrieve_key(rhk, randkey):
    expected_key = randkey
    keyid = get_key_id_from_private_key(expected_key)

    kid, key = rhk.retrieve_rawkey(key_id=keyid)

    assert kid == keyid
    assert key == expected_key
