import logging
import nacl

from nacl.encoding import Base64Encoder

from app.harrie5.modules.decryptsmime import DecryptSMIME
from app.harrie5.modules.decryptec import DecryptEC
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.services.hsm.hardware_security_module import HarrieCrypto
from app.harrie5.utils.api import HarrieSession


# pylint: disable=too-few-public-methods
class RetrieveMedicalDossier:
    encrypted_dossier_fields = [
        'type',
        # 'validate_agb_code_route', wat is dit?
        'source',
        'row_number',
        'filename',
        'bsn',
        'date_of_birth',
        'location',
        'checked_bsn',
        'health_declaration',
        'health_declaration_notes',
        'date_of_vaccination',
        'agb_code',
        'vaccine_name',
        'lot_number',
        'vaccination_number',
        'vaccination_booster',
        'selection_criterion',
        'allow_agb_code',
        'rivm_opt_in',
        'doctor_opt_in',
        'vaccination_complete',
        'zorgnummer',
        'first_name',
        'prefix_surname',  # this is called infix in harrie-5 world
        'surname',
        'applicator',
        'applicator_function',
        'note',
        'island_code',
        'street_name',
        'sedula',
    ]

    def __init__(self):
        self.session = HarrieSession()
        self.hsm = HarrieCrypto()

    def _get_hsm_decrypt_boxes(self):
        retrievehsmkey = RetrieveHSMKey()
        keys = retrievehsmkey.get_all_keys()
        boxes = {}
        for key_id, rawkey in keys.items():
            key = nacl.public.PrivateKey(rawkey, encoder=Base64Encoder)
            boxes[key_id] = nacl.public.SealedBox(key)

        return boxes

    def retrieve(self, endpoint, mark_endpoint, dossier_id, mark=True):
        resp = self.session.get(endpoint)

        payload = resp['registration'].encode()
        keyid_client = resp['keyid_client']

        unpacked = DecryptSMIME.smime_decrypt(dossier_id, payload, self.hsm)

        decrypt_boxes = self._get_hsm_decrypt_boxes()

        result = {}
        for field in self.encrypted_dossier_fields:
            if field in unpacked and unpacked[field]:
                decrypted_value = DecryptEC.decrypt(unpacked[field], decrypt_boxes, keyid_client)
                result[field] = decrypted_value
            elif field in unpacked:
                result[field] = unpacked[field]
                logging.debug('Failing to decrypt field %s from dossier #%s', field, dossier_id)
            else:
                result[field] = None

        # Mark as read
        if mark:
            self.session.post(mark_endpoint)
        return result
