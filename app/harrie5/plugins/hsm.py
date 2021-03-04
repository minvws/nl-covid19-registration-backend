"""
Module for managing HSMs in the HarryCrypto way. Fairly implementation-specific.
Use the HarrieCrypto class and have it delegate functions to the right HSM.

"""
import json

from typing import Any
from multiprocessing import Process, Queue, Lock
from codecs import decode

from pkcs11 import Object as pkcs11_object
from pkcs11 import lib as pkcs11lib
from pkcs11 import Attribute, ObjectClass, Mechanism
from pkcs11.exceptions import NoSuchToken, MultipleObjectsReturned

from tblib import pickling_support

from app.harrie5.config import config

# We need tblibs pickling support in order to pass tracebacks with the
# exceptions raised in the hsm Processes. Since this is the only part of
# the code that touches multiprocessing and it is called from separate
# programs from time to time, we decide to install it here rather than to
# leave a comment reminding people to include this command in their main
pickling_support.install()

class HardwareSecurityModule:
    """
    Class for managing HSM modules.

    Allows for setting up HSM for using a single slot with a certain label, or
    dynamically-ish select a key for use for every decoding step.

    Be sure to use set_object_attrs with the label for the token/key to use before
    using the with(hsm) construction
    """

    def __init__(self, pkcs11module: str, pin_file: str, slot_label: str):
        if not pkcs11module or not pin_file:
            raise TypeError("Need a pkcs11module, label and pin_file to work")

        self.object_label = None
        self.attr_class = None
        self.session = None

        self.pin_file = pin_file
        lib = pkcs11lib(pkcs11module)
        self.token = lib.get_token(token_label=slot_label)

        self.pin = None
        # TODO: base64 encode pin?
        with open(self.pin_file, 'r') as fin:
            self.pin = fin.read().strip()

    @staticmethod
    def _run(in_queue: Queue, out_queue: Queue, module: str,
             pinfile: str, slot_label: str = None):
        """
        Gets data from the queue and executes the first element as a function,
        with the rest of the elements as arguments. More or less is a remote
        execution exploit. TODO: maybe some day make this a bit tighter so
        we're not actually pushing functions around
        """
        connection = HardwareSecurityModule(module, pinfile, slot_label)
        while True:
            queue_entry = in_queue.get()
            allowed = {'decrypt': connection.decrypt,
                       'get_decrypted_object': connection.get_decrypted_object,
                       'set_object_attrs': connection.set_object_attrs}
            tocall = queue_entry[0]
            try:
                if len(queue_entry) == 1 and tocall in allowed:
                    answer = allowed[tocall]([None])
                else:
                    answer = allowed[tocall](*queue_entry[1:])
                out_queue.put(answer)
            # converting every exception into a return value so it can go through the queue
            except BaseException as exception:  # pylint: disable=W0703
                # TODO: add exception info when raising error.
                out_queue.put(exception)

    @staticmethod
    def startserver(in_queue: Queue, out_queue: Queue, module: str,
                    pinfile: str, slot_label: str = None):
        """
        Run as a separate process because pkcs11lib cannot handle two sofiles
        at the same time
        """
        process = Process(target=HardwareSecurityModule._run,
                          args=(in_queue, out_queue, module, pinfile,
                                slot_label),
                          daemon=True)
        process.start()
        return process

    def set_object_attrs(self, object_label, attr_class=ObjectClass.PRIVATE_KEY):
        self.object_label = object_label
        self.attr_class = attr_class

    def __enter__(self) -> pkcs11_object:
        """
        Manages HSM sessions by allowing a 'with hsm:' structure. sets up the
        attributes and gets a encryption key proxy. Opens a session.

        Note: Due to the setup of the HSMs, a single slot(/token) will only
        contain ONE private key. Hence, the first object with the given
        attributes is the only one.
        """
        if self.object_label is None:
            cnf = config['DEFAULT']
            attrs = {Attribute.LABEL: 'KEY MAN key', Attribute.CLASS: self.attr_class}
        else:
            attrs = {Attribute.LABEL: self.object_label, Attribute.CLASS: self.attr_class}

        self.session = self.token.open(user_pin=self.pin, rw=False)
        try:
            all_objects = self.session.get_objects(attrs=attrs)
            res = next(all_objects)
            try:
                next(all_objects)
                raise MultipleObjectsReturned('Multiple objects have been returned. Only one expected')
            except StopIteration:
                return res
        except StopIteration:
            raise NoSuchToken('No token exists with specifications: {}'.format(attrs))  # pylint: disable=raise-missing-from

        return res

    def __exit__(self, exc_type: Any, exc_value: Any, exc_traceback: Any):
        """
        Manages HSM sessions by allowing a 'with hsm:' structure. Closes the session
        """
        try:
            self.session.close()
        finally:
            if exc_type:
                raise exc_type(exc_value).with_traceback(exc_traceback)

    def decrypt(self, message, label=None, mechanism=Mechanism.RSA_PKCS):
        """
        convenience method that will return a plaintext version of the message
        ciphertext provided
        """
        try:
            if label:
                self.set_object_attrs(label)
            with self as hsm_session:
                plaintext = hsm_session.decrypt(message, mechanism=mechanism)
            return plaintext
        except BaseException as exception:  # pylint: disable=W0703
            return exception

    def get_decrypted_object(self, key_serial: str):
        """
        placeholder function for obtaining a DATA object from the hsm
        """
        self.set_object_attrs(key_serial, attr_class=ObjectClass.DATA)
        with self as hsm_session:
            data = hsm_session[Attribute.VALUE]
            jsondata = json.loads(data)

            initialization_vector = decode(jsondata['iv'], 'hex')
            encrypted_key = decode(jsondata['encrypted_key'], 'hex')

        self.set_object_attrs(key_serial, attr_class=ObjectClass.SECRET_KEY)
        with self as hsm_session:
            dbkey = hsm_session.decrypt(encrypted_key, mechanism_param=initialization_vector)

        return dbkey.decode()


class HarrieCrypto:
    """
    Supporting a primary HSM (utimaco) which can contain multiple keys, using
    the key certificate serial as the key slot label. If no such key can be
    found, it is assumed the (single) key from the secondary HSM (yubikey) is
    used. The secondary HSM is set up to use only the one key in a predefined
    slot
    """
    def __init__(self):
        cnf = config['DEFAULT']
        self.yubi_key_serial = cnf['yubi_key_serial']
        self._utimaco_in_queue = Queue()
        self._yubikey_in_queue = Queue()
        self._utimaco_out_queue = Queue()
        self._yubikey_out_queue = Queue()
        # locks to ensure only queuepairs are not used simultaniously
        self._utimaco_lock = Lock()
        self._yubikey_lock = Lock()
        HardwareSecurityModule.startserver(self._utimaco_in_queue,
                                           self._utimaco_out_queue,
                                           cnf['hsm_pkcs_module'],
                                           cnf['hsm_pin_file'],
                                           cnf['hsm_slot_label'])
        HardwareSecurityModule.startserver(self._yubikey_in_queue,
                                           self._yubikey_out_queue,
                                           cnf['yubi_pkcs_module'],
                                           cnf['yubi_pin_file'],
                                           cnf['yubi_slot_label'])

    def decrypt(self, messages, mechanism=Mechanism.RSA_PKCS):
        for key_serial, message in messages.items():
            try:
                return self._utimaco_decrypt(message, key_serial, mechanism)
            except (NoSuchToken, KeyError):
                continue
        # When the key is not in the utimaco, we assume it to be a yubikey key
        with self._yubikey_lock:
            self._yubikey_in_queue.put(('decrypt',
                                        messages[self.yubi_key_serial],
                                        self.yubi_key_serial,
                                        mechanism))
            plaintext = self._yubikey_out_queue.get()
        if isinstance(plaintext, Exception):
            raise plaintext
        return plaintext

    def _utimaco_decrypt(self, message, key_serial, mechanism=Mechanism.RSA_PKCS):
        """
        decode a message using the utimaco HSM or the yubikey, in case the
        utimaco doesn't have the key.
        """
        with self._utimaco_lock:
            self._utimaco_in_queue.put(('set_object_attrs', key_serial))
            self._utimaco_out_queue.get()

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

    def get_aes_key(self, key_serial: str):
        """
        Returns a semiderived key from the key as stored in the hardware security module
        """
        try:
            with self._utimaco_lock:
                self._utimaco_in_queue.put(('get_decrypted_object',
                                            key_serial))
                plaintext = self._utimaco_out_queue.get()
            if isinstance(plaintext, Exception):
                # Exceptions are returned though the queue the same way as
                # return values. Raising this value puts it back to following
                # regular python paradigms
                raise plaintext
        except NoSuchToken:
            # When the key is not in the utimaco, we assume it to be a yubikey key
            with self._yubikey_lock:
                self._yubikey_in_queue.put(('get_decrypted_object',
                                            key_serial))
                plaintext = self._yubikey_out_queue.get()
            if isinstance(plaintext, Exception):
                # Raising the plaintext itself rather than re-raising.
                raise plaintext   # geen from beschikbaar, pylint: disable=raise-missing-from
        return plaintext
