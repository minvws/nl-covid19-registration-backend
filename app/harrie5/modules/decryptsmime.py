
import json
import asn1crypto
import asn1crypto.cms
import asn1crypto.pem
import pkcs11
from Crypto.Cipher import AES
from .thread import Thread


class HSM():
    token = None
    pin = None
    lib = None

    def __init__(self, lib_module, pin_file, label, serial):
        """Context manager class for using the HSM.
        :lib_module: The library to load
        :pin_file: File containing user pin code(s)
        :label: HSM slot label to load
        :serial: Token serial

        Yubikeys do not use token serials, as a workaround we have
        multiple label:pin pairs in the pin_file. Existing token
        labels on the yubikey are matched to the labels in pin_file
        and the matching token is used.

        Token will only be loaded once, when this class is first
        initialized.
        """
        if self.token is None:
            self.lib = pkcs11.lib(lib_module)
            if label == serial:
                # We are using a yubikey, load all pincodes and
                # find corresponding token
                pincodes = {}
                with open(pin_file, 'r') as fin:
                    for line in fin:
                        pincodes.update({
                            lab.strip(): pin.strip()
                            for lab, pin in [line.split(':')]
                        })
                # Need to get token list
                for token in self.lib.get_tokens():
                    if token.label in pincodes:
                        self.pin = pincodes[token.label]
                        self.token = token
                        break
                else:
                    raise Exception(
                        'Fatal: Could not determine which PIN to use')
            else:
                if self.pin is None:
                    with open(pin_file, 'r') as fin:
                        self.pin = fin.read().strip()
                self.token = self.lib.get_token(token_label=label)
        self.attrs = {
            pkcs11.Attribute.LABEL: serial,
            pkcs11.Attribute.CLASS: pkcs11.ObjectClass.PRIVATE_KEY
        }
        self.session = self.token.open(user_pin=self.pin, rw=False)

    def __enter__(self):
        return next(self.session.get_objects(attrs=self.attrs))

    def __exit__(self, exc_type, exc_value, exc_traceback):
        try:
            self.session.close()
        finally:
            if exc_type:
                raise exc_type(exc_value).with_traceback(exc_traceback)


class DecryptSMIME(Thread):
    def __init__(self, inQueue, outQueue=None, config=None):
        super().__init__(inQueue, outQueue, config)
        self.lib = self.config['pkcs_module']
        self.label = self.config['hsm_slot_label']
        self.pin_file = self.config['hsm_pin_file']
        self.start()

    def process(self, message):
        """Decrypt the smime part of the message
        """
        if message.is_rsa_encrypted:
            payload = message.registration
            # Detect PEM in payload
            if not asn1crypto.pem.detect(payload):
                raise Exception(
                    'Could not detect PEM in msg#{}'.format(message.uuid))
            # Get der_bytes
            _, _, der_bytes = asn1crypto.pem.unarmor(payload)
            # Retrive the serial usinf asn1
            asn1obj = asn1crypto.cms.ContentInfo()
            cms = asn1obj.load(der_bytes)
            content = cms['content'].native
            recipient_infos = content['recipient_infos'][0]
            if self.label == 'KEY MAN key':
                # This is a yubikey, set serial to label
                serial = self.label
            else:
                # This is not a yubikey, use serial from content
                serial = '{:040X}'.format(
                    recipient_infos['rid']['serial_number'])
            # Get private key using serial
            with HSM(self.lib, self.pin_file, self.label, serial) as priv:
                aeskey = priv.decrypt(
                    recipient_infos['encrypted_key'],
                    mechanism=pkcs11.Mechanism.RSA_PKCS)
            # Get AES cipher
            enc_content_info = content['encrypted_content_info']
            iv = enc_content_info['content_encryption_algorithm']['parameters']
            enc_content = enc_content_info['encrypted_content']
            cipher = AES.new(aeskey, AES.MODE_CBC, iv)
            # Decrypt
            padded = cipher.decrypt(enc_content)
            # Get the JSON from the padded string (remove padidng ofcourse)
            message.rsa_decrypted = json.loads(padded[:-padded[-1]])
