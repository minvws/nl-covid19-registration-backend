import json
import queue
import logging
import nacl.secret
import nacl.utils
import nacl.hash
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from app.harrie5.config import config
from .inspectionrow import InspectionRow
from app.harrie5.utils import jsonexport
from .databaselogentry import DatabaseLogEntry
from .databasecollection import DatabaseCollection
from nacl.encoding import Base64Encoder, HexEncoder
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey
from app.harrie5.utils.format import compute_identity_hash


class InspectionRequest(ApiJsonGet, ApiJsonPost, DatabaseLogEntry, DatabaseCollection):
    _config_section = "Inspections"

    row_class = InspectionRow
    uuid_field = "id"
    get_endpoint = config[_config_section]['api_get_random']
    post_endpoint = config[_config_section]['api_inspections']

    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, get_response, **kwargs)
        self.app_name = config['DEFAULT']['app_name']
        self.orig_request = get_response
        self.registration = get_response['registration'].encode("ascii") # Input for decrypt SMIME
        self.public_key = get_response.get("public_key", None)
        self._rsa_decrypted = None # Output of decrypt SMIME
        self._ec_decrypted = None # Output of decrypy EC

        _, audit_db_raw_key = RetrieveHSMKey().retrieve_rawkey(filename='audit_db_private_key')
        self.audit_db_private_key = nacl.public.PrivateKey(audit_db_raw_key, encoder=Base64Encoder)
        self.audit_box = nacl.public.SealedBox(self.audit_db_private_key)

        self.errors = []

    @property
    def rsa_decrypted(self):
        return self._rsa_decrypted

    @property
    def query_args(self):
        # These filters are used to build the sql query to search in the backend_db.vaccinations table
        return [{"lot_number": self.lot_number, "year_of_birth": self.date_of_birth}]

    @query_args.setter
    def query_args(self, data):
        pass

    @property
    def is_rsa_encrypted(self) -> bool:
        """Indication if message is still RSA encrypted"""
        return self.rsa_decrypted is None

    @property
    def is_ec_encrypted(self) -> bool:
        """Indication if message is still EC encrypted"""
        return self.ec_decrypted is None

    @rsa_decrypted.setter
    def rsa_decrypted(self, data):
        self._rsa_decrypted = data

    @property
    def ec_decrypted(self):
        return self._ec_decrypted

    @ec_decrypted.setter
    def ec_decrypted(self, data):
        self._ec_decrypted = data

    def check_permission_administrator(self, connection, administrator):
        logging.debug("Permission check for administrator {}".format(administrator))
        query = "SELECT id FROM public.administrators WHERE email = %s \
        AND is_auditor = true"  # nosec
        values = [administrator]
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, values)
                data = cursor.fetchall()
                if len(data) != 1:
                    connection.commit()
                    return False
            connection.commit()
        except Exception as error:
            connection.rollback()
            self.errors.append('Failed to check permissions for registrant')
            raise Exception('ERROR: failed to check permissions for administrator') from error
        return True

    def check_permission(self, connection):
        if not self.check_permission_administrator(connection, self.requester):
            self.errors.append('Administrator is not allowed to create inspection requests')
            return False, "Permission check failed because the administrator isn't permitted \
            to execute inspection requests (is_auditor role is not set)"
        return True, None

    @property
    def filters(self):
        # These filters will be used to search in the encrypted payload from each vaccination row
        return {
            "bsn": self.bsn
        }

    def _encrypt(self, payload, key):
        if not payload:
            payload = ""
        box = nacl.public.SealedBox(nacl.public.PublicKey(key, encoder=Base64Encoder))
        return box.encrypt(payload.encode(), encoder=HexEncoder).decode("utf-8")

    def _encrypt_audit_db(self, value: str, encoder=Base64Encoder):
        return self.audit_box.encrypt(value.encode(), encoder=encoder).decode()

    def as_dict(self, *args, **kwargs):
        out = {"id": self.uuid}
        exported_rows = {}
        count = 0
        for row in self.rows:
            if not row.filter(self.filters):
                continue

            exported_rows[getattr(row, "uuid")] = row.as_dict()
            count += 1
        out["payload"] = {"count": count}
        if exported_rows:
            out["payload"]["result"] = exported_rows

        return out

    @property
    def decrypted_payload(self):
        payload = self.as_dict()["payload"]
        if "result" not in payload or payload["count"] == 0:
            return {}

        result = payload["result"]
        data = {}
        for key in result:
            data = result[key]
            break

        return data

    @property
    def personhash(self):
        data = self.decrypted_payload
        bsn = data.get("bsn")
        date_of_birth = data.get("date_of_birth")
        surname = data.get("surname")

        if (not bsn) or (not date_of_birth) or (not surname):
            logging.warning("Warning missing results, returning empty hash")
            return None
        return compute_identity_hash(bsn, date_of_birth, surname)

    def convert_to_string(self, txt):
        if isinstance(txt, bytes):
            return str(txt, "utf-8")
        return txt

    def write_sql(self):
        if not self.app_name == 'ZKVI':
            return "", []

        oid = config['main']['oid']
        data = self.decrypted_payload
        bsn = None
        date_of_birth = None
        if "bsn" in data:
            bsn = data["bsn"]

        if "date_of_birth" in data:
            date_of_birth = data.get("date_of_birth")

        log = {
            "relation": "dokterassistent",
            "user": self.convert_to_string(self.requester),
            "activity_code": "{},Harrie-5,030001,'Inzage eerdere vaccinatie'".format(oid),
            "user_role": "05",
            "source": "gebruikersinvoer+prod/harrie-5",
            "authorization": "uzi-pas/client-cert",
            "consent_profile": "Geen bijzonderheden",
            "access_control": "TTTF",
            "data": {
                "bsn": self.convert_to_string(bsn),
                "date_of_birth": self.convert_to_string(date_of_birth),
                "user_email": self.convert_to_string(self.requester),
                "user_name": self.convert_to_string(self.registrant_name),
                "user_role_text": self.convert_to_string(self.user_role),
                "organisation": self.convert_to_string(self.organisation),
                "admin_email": self.convert_to_string(self.admin_email),
                "admin_name": self.convert_to_string(self.admin_name),
                "activity": 'Inzage eerdere vaccinatie',
                "reason": self.convert_to_string(self.reason)
            }
        }
        values = {
            'bsn_external': self.personhash,
            'user_email': self.convert_to_string(self.requester),
            'request': self._encrypt_audit_db(json.dumps(log), HexEncoder),
            'event_code': "030001",
            'action_code': "READ",
            'allowed_admin_view': True
        }
        sql = "INSERT INTO audit_trails ({}) VALUES ({})".format(", ".join(values.keys()), #nosec
            ", ".join(['%s'] * len(values)))
        return sql, list(values.values())

    def as_json(self, *args, **kwargs):
        # This data will be submitted back to harrie-4
        is_failed = bool(self.errors)
        data = self.as_dict(*args, **kwargs)
        public_key = self.public_key
        if is_failed:
            data["payload"]["errors"] = self.errors
        data["payload"] = self._encrypt(jsonexport.dumps(data["payload"]), public_key)
        data["is_failed"] = is_failed

        return jsonexport.dumps(data)

    def __getattr__(self, name: str) -> object:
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

        return super().__getattr__(name)
