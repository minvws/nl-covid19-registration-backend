import json
import queue
import logging
from typing import Union
import asn1crypto
import asn1crypto.cms
import asn1crypto.pem
import pkcs11
from Crypto.Cipher import AES  # nosec we use pycryptodome, not pyCrypto. Bandit false positive.
from app.harrie5.models.message import Message
from app.harrie5.modules.thread import HarrieThread
from app.harrie5.services.hsm.hardware_security_module import HarrieCrypto


class DecryptSMIME(HarrieThread):
    def __init__(self, inQueue: Union[queue.Queue, None], outQueue: Union[queue.Queue, None] = None):
        super().__init__(inQueue, outQueue)
        self.hsm = HarrieCrypto()
        self.start()

    # pylint: disable=too-many-locals
    @classmethod
    def smime_decrypt(cls, ref_number: str, payload: dict, hsm: HarrieCrypto) -> dict:
        # Detect PEM in payload
        if not asn1crypto.pem.detect(payload):
            raise ValueError('Could not detect PEM in msg#{}'.format(ref_number))
        # Get der_bytes
        _, _, der_bytes = asn1crypto.pem.unarmor(payload)
        # Retrive the serial usinf asn1
        asn1obj = asn1crypto.cms.ContentInfo()
        cms = asn1obj.load(der_bytes)
        content = cms['content'].native

        serials_and_keys = {'{:040X}'.format(rinfo['rid']['serial_number']): rinfo['encrypted_key']
                            for rinfo in content['recipient_infos']}

        # Get private key using serial
        aeskey = hsm.decrypt(serials_and_keys, mechanism=pkcs11.Mechanism.RSA_PKCS)

        # Get AES cipher
        enc_content_info = content['encrypted_content_info']
        iv = enc_content_info['content_encryption_algorithm']['parameters'] #pylint: disable=invalid-name
        enc_content = enc_content_info['encrypted_content']
        cipher = AES.new(aeskey, AES.MODE_CBC, iv)
        # Decrypt
        padded = cipher.decrypt(enc_content)
        return json.loads(padded[: -padded[-1]])

    def process(self, message: Message):  # pylint: disable=too-many-locals
        """Decrypt the smime part of the message"""
        if message.is_rsa_encrypted:
            payload = message.registration
            # Get the JSON from the padded string (remove padidng ofcourse)
            message.rsa_decrypted = self.smime_decrypt(message.uuid, payload, self.hsm)

    def stop(self):
        logging.debug('Stopping thread %s cleanly', self.name)
        self.in_queue.put("stop")
        self.stop_event.set()
