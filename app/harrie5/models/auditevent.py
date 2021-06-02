import json
import logging
import nacl.hash
import nacl.utils
import nacl.secret
import nacl.public
from nacl.encoding import Base64Encoder, HexEncoder
from app.harrie5.config import config
from app.harrie5.models.model import Model
from app.harrie5.utils.format import compute_identity_hash
from app.harrie5.services.hsm.retrievehsmkey import RetrieveHSMKey


class AuditEvent(Model):
    _config_section = "Audits"

    uuid_field = "id"
    encrypted_data = {}
    decrypted_data = {}

    write_columns = { 
        "user_email": "user_email",
        "request": "request",
        "bsn_external": "bsn_external",
        "event_code": "event_code",
        "action_code": "action_code",
        "allowed_admin_view": "allowed_admin_view",
        "failed": "failed",
        "log_time": "log_time"
    }

    redis_read_table = config["AuditEvents"]["table"]
    redis_delete_table = config["AuditEvents"]["table"]

    def decrypt_value(self, value):
        keyid, key = RetrieveHSMKey().retrieve_rawkey(filename='audit_event_private_key')
        key = nacl.public.PrivateKey(key, encoder=Base64Encoder)
        box = nacl.public.SealedBox(key)
        value_decrypted = box.decrypt(value, encoder=Base64Encoder)
        return (
            value_decrypted.decode()
            if isinstance(value_decrypted, bytes)
            else value_decrypted
    )

    def _encrypt_audit_db(self, value: str, encoder=Base64Encoder):
        audit_key_id, audit_rawkey = RetrieveHSMKey().retrieve_rawkey(filename='audit_db_key')
        audit_key = nacl.public.PublicKey(audit_rawkey, encoder=encoder)
        audit_box = nacl.public.SealedBox(audit_key)
        return audit_box.encrypt(value.encode(), encoder=HexEncoder).decode()

    def convert_to_string(self, txt):
        if isinstance(txt, bytes):
            return str(txt, "utf-8")
        return txt

    def write_sql(self):
        sql = ""
        values = []
        keys = list(self.write_columns.keys())
        self.decrypted_data = self.decrypt_value(self.encrypted_data)
        if not self.decrypted_data:
            raise Exception("Failed to decrypt data")

        self.decrypted_data = json.loads(self.decrypted_data)
        log_time = self.decrypted_data.get("timestamp")
        self.decrypted_data = self.decrypted_data.get("data")

        request_log = {
            "relation": self.decrypted_data.get("relation"),
            "user": self.decrypted_data.get("user"),
            "activity": self.decrypted_data.get("activity"),
            "activity_code": self.decrypted_data.get("activity_code"),
            "user_role": self.decrypted_data.get("role"),
            "access_control": self.decrypted_data.get("access_control"),
            "consent_profile": self.decrypted_data.get("consent_profile"),
            "authorization": self.decrypted_data.get("authorization"),
            "source": self.decrypted_data.get("source"),
            "data": self.decrypted_data.get("data")
        }

        values = [
            # user_email
            "Automated Process",
            # encrypted request
            self._encrypt_audit_db(json.dumps(request_log)),
            # bsn external
            compute_identity_hash(
                self.decrypted_data.get("bsn"),
                self.decrypted_data.get("date_of_birth"),
                self.decrypted_data.get("surname")
            ),
            # event code
            self.decrypted_data.get("event_code"),
            # action code
            self.decrypted_data.get("action_code"),
            # allowed_admin_view
            self.decrypted_data.get("allowed_admin_view"),
            # failed
            self.decrypted_data.get("failed"),
            # log time
            log_time
        ]

        sql = (
            "INSERT INTO public.audit_trails " # nosec
            "({}) VALUES ({}) "
            .format(
            ", ".join(keys),
            ', '.join(['%s'] * len(self.write_columns)))
        )

        return sql, values
