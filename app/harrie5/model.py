import time
import traceback
import io


class Message(object):

    def __init__(self, id, payload, errQueue=None):
        self._id = id
        self._payload = payload
        self._error = None
        self._exception = None
        self.stage = None
        self._metrics = {}
        self.notification = None
        self.rsa_decrypted = None
        self.ec_decrypted = None
        self.validations = {}
        self.errQueue = errQueue

    @property
    def id(self):
        """Message id
        """
        return self._id

    @property
    def error(self):
        """Error text if message is in error
        """
        return self._error

    @property
    def exception(self):
        """Exception object that caused error
        """
        return self._exception

    @property
    def payload(self):
        """The message payload, RSA encrypted message data
        """
        return self._payload

    @property
    def fields(self):
        """The available message fields in RSA decrypted message
        """
        if self.rsa_decrypted is not None:
            return self.rsa_decrypted.keys()
        return None

    @property
    def is_rsa_encrypted(self):
        """Indication if message is still RSA encrypted
        """
        return self.rsa_decrypted is None

    @property
    def is_ec_encrypted(self):
        """Indication if message is still EC encrypted
        """
        return self.ec_decrypted is None

    @property
    def metrics(self):
        """Start and stop times of the seperate modules
        """
        return self._metrics

    def __getattr__(self, name):
        """Return a message field as property, will automatically get the
        best result
        """
        if self.ec_decrypted is not None:
            # EC decryption was done, look there first
            if name in self.ec_decrypted:
                return self.ec_decrypted[name]
        if self.rsa_decrypted is not None:
            # Not found in ec_decrypted, check rsa_decrypted
            if name in self.rsa_decrypted:
                return self.rsa_decrypted[name].encode()
        if self.payload is not None:
            # Finally check in payload
            if name in self.payload:
                return self.payload[name].encode()
        raise AttributeError()

    def validated(self, name, value):
        """Indicate result of validation :name:
        :name: Validator name
        :value: Validator result, True or False
        """
        self.validations[name] = value

    def setError(self, message, exc=None):
        """Set message errorstate en move message to errorqueue
        :message: The error message
        :exc: The exception that caused the errorstate
        """
        self._error = message
        with io.StringIO() as trc:
            traceback.print_exc(file=trc)
            self._exception = trc.getvalue()
        if self.errQueue is not None:
            self.errQueue.put(self)

    def moduleStart(self, name):
        """Set start time of module in message metrics
        :name: Name of current module
        """
        self.stage = name
        self._metrics[name] = {'start': time.time()}

    def moduleStop(self, name):
        """Set stop time of module in message metrics
        :name: Name of current module
        """
        self.stage = 'after {}'.format(name)
        self._metrics[name]['stop'] = time.time()
