
import json
import asn1crypto
import asn1crypto.cms
import asn1crypto.pem
import pkcs11
from Crypto.Cipher import AES
from .thread import Thread


class KeySession():
    token = None

    def __init__(self, lib_module, pin, label, serial):
        if self.token is None:
            self.token = pkcs11.lib(lib_module).get_token(token_label=label)
        self.attrs = {
            pkcs11.Attribute.LABEL: serial,
            pkcs11.Attribute.CLASS: pkcs11.ObjectClass.PRIVATE_KEY
        }
        self.session = self.token.open(user_pin=pin, rw=False)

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
        self.pin = self.config['userpin']
        self.start()

    def process(self, message):
        """Decrypt the smime part of the message
        """
        if message.is_rsa_encrypted:
            payload = message.registration
            # Detect PEM in payload
            if not asn1crypto.pem.detect(payload):
                raise Exception(
                    'Could not detect PEM in msg#{}'.format(message.id))
            # Get der_bytes
            _, _, der_bytes = asn1crypto.pem.unarmor(payload)
            # Retrive the serial usinf asn1
            asn1obj = asn1crypto.cms.ContentInfo()
            cms = asn1obj.load(der_bytes)
            content = cms['content'].native
            recipient_infos = content['recipient_infos'][0]
            serial = '{:040X}'.format(recipient_infos['rid']['serial_number'])
            # Get private key using serial
            with KeySession(self.lib, self.pin, self.label, serial) as priv:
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
