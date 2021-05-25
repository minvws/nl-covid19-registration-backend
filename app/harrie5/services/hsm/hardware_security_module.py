"""
Module for managing HSMs in the HarryCrypto way. Fairly implementation-specific
Use the HarrieCrypto class and have it delegate functions to the right HSM.

"""
import logging
import re
from signal import SIGTERM
from logging import critical
from os import getpgid, kill
from sys import exit as sysexit
from threading import Thread
from socket import socket, AF_INET, SOCK_STREAM, SHUT_RDWR, SOL_SOCKET, SO_REUSEADDR
from json import loads as json_loads
from subprocess import run, PIPE  # nosec: ja we weten dat run heel eng is
from pickle import loads, dumps  # nosec: B301:blacklist

from multiprocessing import Process, Queue, Lock
from queue import Empty
from codecs import encode, decode

from pkcs11 import Object as pkcs11_object, PinIncorrect
from pkcs11 import lib as pkcs11lib
from pkcs11 import Attribute, ObjectClass, Mechanism, KeyType
from pkcs11.exceptions import NoSuchToken, MultipleObjectsReturned

from tblib import pickling_support

from app.harrie5.config import config
from app.harrie5.plugins.encpin import derive_key_material, read_pinfile
from app.harrie5.exceptions.nosyncexception import NoSyncException
from app.harrie5.exceptions.kamikaze_exception import KamikazeException

# We need tblibs pickling support in order to pass tracebacks with the
# exceptions raised in the hsm Processes. Since this is the only part of
# the code that touches multiprocessing and it is called from separate
# programs from time to time, we decide to install it here rather than to
# leave a comment reminding people to include this command in their main
pickling_support.install()

# The AESLOCK and AESDATA variables contain the derived key material and are
# global so they can be filled in once and be reused for both pinfiles
AESDATA = None
AESLOCK = Lock()

UNPAD_RE = re.compile(r'^(0{2}){1,}')


class CannotDecryptException(NoSyncException, KamikazeException):
    def __init__(self, *args, **kwargs):
        """
        If there is a problem within the HSM code, this will eventually emit
        into a CannotDecryptException. If the 'kill_on_crypto_error' variable
        is defined and set to True, this will result in the whole program
        crashing.
        """
        # super(CannotDecryptException, self).__init__()
        super().__init__(*args, **kwargs)
        try:
            message = kwargs['message']
        except KeyError:
            if len(args) > 0:
                message = args[0]
            else:
                message = "Undefined Reasons"

        try:
            self.die_on_crypto_error = config['DEFAULT']['kill_on_crypto_error'].lower() in ['true', 'on', 'yes', '1']
        except KeyError:
            self.die_on_crypto_error = False
        if self.die_on_crypto_error:
            report_and_kill(message)


def report_and_kill(reason):
    critical(reason)
    kill(getpgid(0), SIGTERM)
    sysexit(1)


def get_pincode(pinfile):
    global AESLOCK, AESDATA
    try:
        is_encrypted = config['DEFAULT']['pinfile_encryption'].lower() in ['true', 'on', 'yes', '1']
    except KeyError:
        is_encrypted = False

    if is_encrypted:
        salt_file = config['DEFAULT']['salt_file']
        with AESLOCK:
            if AESDATA is None:
                critical("Please give password using systemd-tty-ask-password-agent")
                passphrase = run('/usr/bin/systemd-ask-password', check=True,
                                 stdout=PIPE).stdout.strip()  # nosec: Een hardcoded string kan niet untrusted input geven
                critical("Password received, thank you")
                AESDATA = derive_key_material(passphrase, salt_file)
        try:
            return read_pinfile(pinfile, AESDATA).decode('UTF-8')
        except UnicodeDecodeError:
            report_and_kill("pincode contains invalid unicode, probably the "
                            "wrong passphrase has been provided")
            raise

    with open(pinfile, 'r') as file_descriptor:
        try:
            return file_descriptor.read().strip()
        except UnicodeDecodeError:
            report_and_kill("pinfile %s contains invalid unicode; pinfile is "
                            "probably encrypted but pinfile_encryption is not "
                            "set to True" % pinfile)
            raise


class HardwareSecurityModule:
    """
    Class for managing HSM modules.

    Allows for setting up HSM for using a single slot with a certain label, or
    dynamically-ish select a key for use for every decoding step.
    """

    def __init__(self, pkcs11module: str, pin_code: str, slot_label: str):
        if not pkcs11module or not pin_code:
            raise TypeError("Need a pkcs11module, label and pin_code to work")

        self.object_label = None
        self.attr_class = None
        self.session = None

        lib = pkcs11lib(pkcs11module)
        self.token = lib.get_token(token_label=slot_label)

        self.pin = pin_code

    @staticmethod
    def _run(in_queue: Queue, out_queue: Queue, module: str,
             pincode: str, slot_label: str = None):
        """
        Gets data from the queue and executes the first element as a function,
        with the rest of the elements as arguments. More or less is a remote
        execution exploit. TODO: maybe some day make this a bit tighter so
        we're not actually pushing functions around
        """
        connection = HardwareSecurityModule(module, pincode, slot_label)
        while True:
            try:
                queue_entry = in_queue.get()
                allowed = {'decrypt': connection.decrypt,
                           'test_pin': connection.test_pin,
                           'get_decrypted_object':
                           connection.get_decrypted_object,
                           'get_key_ids': connection.get_key_ids}
                tocall = queue_entry[0]
                if len(queue_entry) == 1 and tocall in allowed:
                    answer = allowed[tocall]()
                else:
                    answer = allowed[tocall](*queue_entry[1:])
                out_queue.put(answer)
            # converting every exception into a return value so it can go
            # through the queue
            except BaseException as exception:  # pylint: disable=broad-except
                # TODO: add exception info when raising error.
                out_queue.put(exception)

    @staticmethod
    def startserver(in_queue: Queue, out_queue: Queue, module: str,
                    pincode: str, slot_label: str = None):
        """
        Run as a separate process because pkcs11lib cannot handle two sofiles
        at the same time
        """
        process = Process(target=HardwareSecurityModule._run,
                          args=(in_queue, out_queue, module, pincode,
                                slot_label),
                          daemon=True)
        process.start()
        return process

    def test_pin(self):
        """
        Opens and closes the hsm in order to check the correctness of the
        pincode; raises a PinIncorrect if the pincode is incorrect
        """
        session = self.token.open(user_pin=self.pin, rw=False)
        session.close()

    def open_aes_key_session(self, attr_class):
        self.session = self.token.open(user_pin=self.pin, rw=False)
        return self.session.get_objects(attrs={Attribute.CLASS: attr_class,
                                               Attribute.KEY_TYPE: KeyType.AES})

    def open_session(self, object_label: str, attr_class: ObjectClass = ObjectClass.PRIVATE_KEY) -> pkcs11_object:
        """
        opening HSM sessions. sets up the
        attributes and gets a encryption key proxy. Opens a session.

        Note: Due to the setup of the HSMs, a single slot(/token) will only
        contain ONE private key. Hence, the first object with the given
        attributes is the only one.
        """
        self.object_label = object_label
        self.attr_class = attr_class

        if self.object_label is None:
            # yubikeys have statically named key objects
            # hence we give it the static key here
            attrs = {Attribute.LABEL: 'KEY MAN key',
                     Attribute.CLASS: self.attr_class}
        else:
            attrs = {Attribute.LABEL: self.object_label,
                     Attribute.CLASS: self.attr_class}

        self.session = self.token.open(user_pin=self.pin, rw=False)
        try:
            all_objects = self.session.get_objects(attrs=attrs)
            res = next(all_objects)
            try:
                next(all_objects)
                raise MultipleObjectsReturned('Multiple objects have been '
                                              'returned. Only one expected')
            except StopIteration:
                return res
        except StopIteration as error:
            raise NoSuchToken('No token exists with specifications: {}'.format(attrs)) from error

        return res

    def close_session(self):
        """
        Closes the running HSM session
        """
        if self.session:
            self.session.close()

    def decrypt(self, message, label=None, mechanism=Mechanism.RSA_PKCS):
        """
        convenience method that will return a plaintext version of the message
        ciphertext provided
        """
        try:

            hsm_session = self.open_session(label)
            return hsm_session.decrypt(message, mechanism=mechanism)
        finally:
            self.close_session()

    def get_key_ids(self):
        try:
            keys = self.open_aes_key_session(ObjectClass.SECRET_KEY)
            key_ids = []
            for key in keys:
                key_ids.append(key.label)
            return key_ids
        finally:
            self.close_session()

    def get_decrypted_object(self, key_serial: str):
        """
        placeholder function for obtaining a DATA object from the hsm
        """
        try:
            hsm_session = self.open_session(key_serial,
                                            attr_class=ObjectClass.DATA)
            data = hsm_session[Attribute.VALUE]
            jsondata = json_loads(data)

            initialization_vector = decode(jsondata['iv'], 'hex')
            encrypted_key = decode(jsondata['encrypted_key'], 'hex')
        finally:
            self.close_session()

        try:
            hsm_session = self.open_session(key_serial,
                                            attr_class=ObjectClass.SECRET_KEY)
            dbkey = hsm_session.decrypt(encrypted_key,
                                        mechanism_param=initialization_vector)
        finally:
            self.close_session()

        return dbkey.decode()


class HarrieCrypto:  # pylint: disable=too-many-instance-attributes
    def __init__(self):
        self.connect_lock = Lock()
        self.harrie_socket = None

    def handle_connection(self, function_name, data=None):
        with self.connect_lock:
            if data is None:
                packet = function_name
            else:
                packet = function_name + data
            socket_port = int(config['DEFAULT']['harriecrypto_port'])
            self.harrie_socket = socket(AF_INET, SOCK_STREAM)
            self.harrie_socket.connect(("127.0.0.1", socket_port))
            self.harrie_socket.send(packet)
            receive = self.harrie_socket.recv(4096)
            result = loads(receive)  # nosec: B301:blacklist
            self.harrie_socket.close()
        if isinstance(result, Exception):
            raise result
        return result

    def decrypt(self, data):
        return self.handle_connection(b'decrypt', dumps(data))

    def get_aes_key(self, data):
        return self.handle_connection(b'get_aes_key', dumps(data))

    def get_aes_keys(self):
        return self.handle_connection(b'get_aes_keys')


class HarrieCryptoServer:  # pylint: disable=too-many-instance-attributes
    """
    Supporting a primary HSM (utimaco) which can contain multiple keys, using
    the key certificate serial as the key slot label. If no such key can be
    found, it is assumed the (single) key from the secondary HSM (yubikey) is
    used. The secondary HSM is set up to use only the one key in a predefined
    slot
    """

    def __init__(self):
        cnf = config['DEFAULT']
        try:
            self.utimaco_disabled = cnf['hsm_disabled'].lower() in ['true', 'on', 'yes']
        except KeyError:
            self.utimaco_disabled = False
        try:
            self.yubikey_disabled = cnf['yubi_disabled'].lower() in ['true', 'on', 'yes']
        except KeyError:
            self.yubikey_disabled = False


        self._utimaco_in_queue = Queue()
        self._yubikey_in_queue = Queue()

        self._utimaco_out_queue = Queue()
        self._yubikey_out_queue = Queue()
        # locks to ensure only queuepairs are not used simultaniously

        if not self.utimaco_disabled:
            self._utimaco_lock = Lock()
            with self._utimaco_lock:
                self.utimacoproc = HardwareSecurityModule.startserver(self._utimaco_in_queue,
                                                                    self._utimaco_out_queue,
                                                                    cnf['hsm_pkcs_module'],
                                                                    get_pincode(cnf['hsm_pin_file']),
                                                                    cnf['hsm_slot_label'])
        if not self.yubikey_disabled:
            self.yubi_key_serial = cnf['yubi_key_serial']
            self._yubikey_lock = Lock()
            with self._yubikey_lock:
                self.yubiproc = HardwareSecurityModule.startserver(self._yubikey_in_queue,
                                                                self._yubikey_out_queue,
                                                                cnf['yubi_pkcs_module'],
                                                                get_pincode(cnf['yubi_pin_file']),
                                                                cnf['yubi_slot_label'])
        if self.utimaco_disabled and self.yubikey_disabled:
            report_and_kill("Both HSM devices have been disabled; you cannot decrypt data without them")

        self.stop_thread = False
        self.test_pin_else_die()

        self.socket_port = int(config['DEFAULT']['harriecrypto_port'])

        self.harrie_socket = socket(AF_INET, SOCK_STREAM)
        self.harrie_socket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)

    @staticmethod
    def shutdown_socket(connection):
        try:
            connection.shutdown(SHUT_RDWR)
        except OSError as error:
            if error.errno != 107:
                raise
        connection.close()

    def run_connection(self, connection):
        noarg_function_table = {b'get_aes_keys': self.get_aes_keys}
        arg_function_table = {b'decrypt': self.decrypt,
                              b'get_aes_key': self.get_aes_key}

        while not self.stop_thread:
            data = connection.recv(65536)
            if data == b'':
                self.shutdown_socket(connection)
                return
            # TODO: call functions
            for name, function in noarg_function_table.items():
                if data == name:
                    try:
                        data_result = function()
                    except Exception as error:  # pylint:disable=broad-except
                        data_result = error

                    break
            else:
                for name, function in arg_function_table.items():
                    if data.startswith(name):
                        argument = data[len(name):]
                        try:
                            data_result = function(loads(argument))
                        except Exception as error:  # pylint: disable=broad-except
                            data_result = error
                        break
                else:
                    raise RuntimeError(data)
            data_result = dumps(data_result)
            connection.send(data_result)
        self.shutdown_socket(connection)

    def run_server(self):
        self.harrie_socket.bind(("127.0.0.1", self.socket_port))
        self.harrie_socket.listen(10)
        while not self.stop_thread:
            try:
                (connection, _) = self.harrie_socket.accept()
                Thread(target=self.run_connection, args=[connection], daemon=True).start()
            except OSError as error:
                if error.errno != 22:
                    raise

    def stop(self):
        self.stop_thread = True
        self.shutdown_socket(self.harrie_socket)

    def test_pin_else_die(self):
        """
        tests whether the pin code is correct and continues functioning, or,
        when the pincode is wrong, kills the main thread to stop the program
        from continuing
        """
        if self.utimaco_disabled and self.yubikey_disabled:
            report_and_kill("Both HSM devices have been disabled; you cannot decrypt data without them")

        if not self.utimaco_disabled:
            self._utimaco_in_queue.put(('test_pin',))
            try:
                plaintext = self._utimaco_out_queue.get(timeout=5)
            except Empty:
                report_and_kill('Could not test utimaco pin in a reasonable time. Likely the HSM code has crashed')
            if isinstance(plaintext, PinIncorrect):
                # When the pincode is incorrect, this will stay incorrect until
                # the code has been changed. If we keep trying the same pin over
                # and over again, it will lock the device, rendering it unusable
                # Hence, we will kill the main process
                # to die when this occurs
                report_and_kill("Utimaco Pin Is Incorrect, please correct the contents in the pinfile")

        if not self.yubikey_disabled:
            self._yubikey_in_queue.put(('test_pin',))
            try:
                plaintext = self._yubikey_out_queue.get(timeout=0.5)
            except Empty:
                report_and_kill('Could not test yubico pin in a reasonable time. Likely the HSM code has crashed')
            if isinstance(plaintext, PinIncorrect):
                report_and_kill("Yubikey Pin Is Incorrect, please correct the contents in the pinfile")

    def decrypt(self, messages, mechanism=Mechanism.RSA_PKCS):
        if not self.utimaco_disabled:
            for key_serial, message in messages.items():
                key_serial = UNPAD_RE.sub('', key_serial) # HSM Strips 0x00, so we must also do so.
                try:
                    logging.info("Sucessfully decrypted")
                    return self._utimaco_decrypt(message, key_serial, mechanism)
                except (NoSuchToken, KeyError):
                    # In this situation the utimaco just doesn't have the key in
                    # question. This is expected behaviour so we can just continue
                    logging.debug("Utimaco does not have key: %s", key_serial)
                    continue
                except PinIncorrect:
                    # When the pincode is incorrect, this will stay incorrect until
                    # the code has been changed. If we keep trying the same pin over
                    # and over again, it will lock the device, rendering it unusable
                    # Hence, we will kill the main process
                    # to die when this occurs
                    report_and_kill("Utimaco Pin Is Incorrect")
        # When the key is not in the utimaco, we assume it to be a yubikey key
        if self.yubikey_disabled:
            raise CannotDecryptException('Utimaco could not decrypt and yubikey is disabled')
        with self._yubikey_lock:
            try:
                self._yubikey_in_queue.put(('decrypt',
                                            messages[self.yubi_key_serial],
                                            None,
                                            mechanism))
            except KeyError as error:
                raise CannotDecryptException("No message with Yubikey serial found") from error

            plaintext = self._yubikey_out_queue.get()

        if isinstance(plaintext, Exception):
            if isinstance(plaintext, PinIncorrect):
                # When the pincode is incorrect, this will stay incorrect until
                # the code has been changed. If we keep trying the same pin
                # over and over again, it will lock the device, rendering it
                # unusable Hence, we will kill the main process to die when
                # this occurs
                report_and_kill("Yubikey Pin Is Incorrect")
            raise CannotDecryptException from plaintext

        return plaintext

    def _utimaco_decrypt(self, message, key_serial,
                         mechanism=Mechanism.RSA_PKCS):
        """
        decode a message using the utimaco HSM or the yubikey, in case the
        utimaco doesn't have the key.
        """
        with self._utimaco_lock:
            self._utimaco_in_queue.put(('decrypt',
                                        message,
                                        key_serial,
                                        mechanism))
            plaintext = self._utimaco_out_queue.get()
        if isinstance(plaintext, Exception):
            # Exceptions are returned though the queue the same way as
            # return values. Raising this value puts it back to following
            # regular python paradigms
            raise plaintext
        return plaintext

    def get_aes_keys(self):
        with self._utimaco_lock:
            self._utimaco_in_queue.put(('get_key_ids',
                                        ))
            key_ids = self._utimaco_out_queue.get()

        key_ids = [x for x in key_ids if x != '']

        keys = {}

        for key_id in key_ids:
            key = self.get_aes_key(key_id)
            if len(key) > 63:  # This key is in hex; convert to base64
                key = encode(decode(key, hex), 'base64').strip()
            keys[key_id] = key
        return keys

    def get_aes_key(self, key_serial: str):
        """
        Returns a semiderived key from the key as stored in the hardware
        security module
        """
        if self.utimaco_disabled:
            raise NoSuchToken

        with self._utimaco_lock:
            self._utimaco_in_queue.put(('get_decrypted_object',
                                        key_serial))
            plaintext = self._utimaco_out_queue.get()
        if isinstance(plaintext, Exception):
            if isinstance(plaintext, PinIncorrect):
                # When the pincode is incorrect, this will stay incorrect
                # until the code has been changed. If we keep trying the same
                # pin over and over again, it will lock the device, rendering
                # it unusable Hence, we will kill the main process to die when
                # this occurs
                report_and_kill("Utimaco Pin Is Incorrect")
            # Exceptions are returned though the queue the same way as
            # return values. Raising this value puts it back to following
            # regular python paradigms
            raise CannotDecryptException(plaintext.__repr__()) from plaintext

        return plaintext
