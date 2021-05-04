from os.path import isfile
from socket import socket, AF_INET6, SOCK_STREAM, SOL_SOCKET, SO_REUSEADDR, SHUT_RDWR

from threading import Thread
from multiprocessing import Process, Lock

from unittest.mock import patch
import pytest

from asn1crypto.x509 import Certificate
from asn1crypto.pem import unarmor
from Crypto.PublicKey.RSA import import_key  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.
from Crypto.Cipher import PKCS1_v1_5  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.

from app.harrie5.config import config
from app.harrie5.services.hsm.hardware_security_module import HarrieCryptoServer, HarrieCrypto, CannotDecryptException


class MyMockException(Exception):
    pass


def report_and_error(reason):
    raise MyMockException(reason)


@pytest.fixture
def utimaco():
    with open('ontvanger.pem', 'r') as open_file:
        certificate = open_file.read()

    utimacokey = import_key(certificate),
    _, _, der_bytes = unarmor(certificate.encode('ASCII'))
    cert = Certificate.load(der_bytes)
    utimacoserial = '{:040X}'.format(cert.serial_number)

    return {
        'key': utimacokey[0],
        'serial': utimacoserial
    }

@pytest.fixture()
def yubi(mocker):
    with open('yubi.pem', 'r') as open_file:
        certificate = open_file.read()

    yubikey = import_key(certificate)
    _, _, der_bytes = unarmor(certificate.encode('ASCII'))
    cert = Certificate.load(der_bytes)
    yubiserial = '{:040X}'.format(cert.serial_number)

    mocker.patch.dict(config['DEFAULT'], {'yubi_key_serial': yubiserial})

    return {
        'key': yubikey,
        'serial': yubiserial
    }

@pytest.fixture(scope='module')
@pytest.mark.usefixtures('yubi')
def harriecrypto():
    yield HarrieCrypto()

@pytest.mark.skipif(not isfile('ontvanger.pem'), reason="ontvanger.pem not found, cannot run test.")
class TestHardwareSecurityModule:

    def helper_test_decrypt(self, harriecrypto, utimacokey, utimacoserial, yubikey, yubiserial):
        plaintext = b"test string"

        encrypted_data = PKCS1_v1_5.new(utimacokey).encrypt(plaintext)
        assert encrypted_data != plaintext
        decrypted = harriecrypto.decrypt({utimacoserial: encrypted_data})
        assert plaintext == decrypted

        encrypted_data = PKCS1_v1_5.new(yubikey).encrypt(plaintext)
        assert encrypted_data != plaintext
        decrypted = harriecrypto.decrypt({yubiserial: encrypted_data})
        assert plaintext == decrypted

    @patch('app.harrie5.services.hsm.hardware_security_module.report_and_kill', report_and_error)
    def test_pin(self):
        # Using a random port since we're not communicating with this one
        old_socket_port = config['DEFAULT']['harriecrypto_port']
        config.set('DEFAULT', 'harriecrypto_port', '0')
        # ran regularly there should be no problem
        hcs = HarrieCryptoServer()
        hcs.test_pin_else_die()
        hcs.stop()

        # when we change the pin, the (altered) report_and_die function should be called
        pinfile = 'secrets/wrong.pin'
        with open(pinfile, 'w') as openfile:
            openfile.write('This is not the real pincode')

        oldconfig = config.get('DEFAULT', 'yubi_pin_file')
        config.set('DEFAULT', 'yubi_pin_file', pinfile)

        with pytest.raises(MyMockException):
            hcs = HarrieCryptoServer()
            hcs.test_pin_else_die()

        # should be superfluous, but better to fix the config then to keep it wrong
        config.set('DEFAULT', 'yubi_pin_file', oldconfig)
        # and it should now not give errors anymore
        hcs = HarrieCryptoServer()
        hcs.test_pin_else_die()
        hcs.stop()

        config.set('DEFAULT', 'harriecrypto_port', old_socket_port)

    def test_decrypt(self, mocker, hsm_cryptoserver, harriecrypto, utimaco, yubi):
        """tests if decryption can be done at all with both the utimaco and backup yubikey"""
        utimacokey = utimaco['key']
        utimacoserial = utimaco['serial']
        yubikey = yubi['key']
        yubiserial = yubi['serial']

        mocker.patch.object(hsm_cryptoserver, 'yubi_key_serial', yubiserial)

        self.helper_test_decrypt(harriecrypto, utimacokey, utimacoserial, yubikey, yubiserial)

    def test_decrypt_threads(self, mocker, hsm_cryptoserver, harriecrypto, utimaco, yubi):
        utimacokey = utimaco['key']
        utimacoserial = utimaco['serial']
        yubikey = yubi['key']
        yubiserial = yubi['serial']

        mocker.patch.object(hsm_cryptoserver, 'yubi_key_serial', yubiserial)

        threads = []
        for threadno in 1, 2, 3, 4, 5:
            thread = Thread(target=self.helper_test_decrypt, name='thread%i' % threadno, args=(harriecrypto, utimacokey, utimacoserial, yubikey, yubiserial), daemon=True)
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()

        procs = []
        for procno in 1, 2, 3, 4, 5:
            proc = Process(target=self.helper_test_decrypt, name='proc%i' % procno, args=(harriecrypto, utimacokey, utimacoserial, yubikey, yubiserial))
            procs.append(proc)
            proc.start()
        for proc in procs:
            proc.join()

    def test_decrypt_keeps_working(self, mocker, hsm_cryptoserver, harriecrypto, utimaco, yubi):
        """Tests if the decryption engine is still running after it has been sent a broken request"""
        utimacokey = utimaco['key']
        utimacoserial = utimaco['serial']
        yubikey = yubi['key']
        yubiserial = yubi['serial']

        mocker.patch.object(hsm_cryptoserver, 'yubi_key_serial', yubiserial)

        self.helper_test_decrypt(harriecrypto, utimacokey, utimacoserial, yubikey, yubiserial)
        with pytest.raises(CannotDecryptException):
            harriecrypto.decrypt({"nonexistent serial": "undecodable data"})
        self.helper_test_decrypt(harriecrypto, utimacokey, utimacoserial, yubikey, yubiserial)
