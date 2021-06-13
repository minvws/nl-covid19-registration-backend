import queue
import json
import logging
import nacl.secret
import nacl.utils
import nacl.hash
from uuid import uuid4
from nacl.encoding import Base64Encoder, HexEncoder
from app.harrie5.utils import jsonexport
from app.harrie5.utils.format import compute_identity_hash
from app.harrie5.services.hsm import RetrieveHSMKey
from app.harrie5.config import config
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from .auditrow import AuditRow
from .databaselogentry import DatabaseLogEntry
from .databasecollection import DatabaseCollection


class AuditRequest(ApiJsonGet, ApiJsonPost, DatabaseLogEntry, DatabaseCollection):
    _config_section = "Audits"

    row_class = AuditRow
    uuid_field = "id"
    get_endpoint = config[_config_section]["api_get_request"]
    post_endpoint = config[_config_section]["api_post_response"]

    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, get_response, **kwargs)
        self.orig_request = get_response
        self.registration = get_response['registration'].encode("ascii") # Input for decrypt SMIME
        self._rsa_decrypted = None # Output of decrypt SMIME
        self._ec_decrypted = None # Output of decrypy EC

        self.created_at         = get_response.get("created_at",           None)
        self.updated_at         = get_response.get("updated_at",           None)
        self.requester          = get_response.get("requester",            None)
        self.public_key         = get_response.get("public_key",           None)
        self.keyid_server       = get_response.get("keyid_server",         None)
        self.keyid_client       = get_response.get("keyid_client",         None)
        self.offset             = get_response.get("request_offset",       None)
        self.start_date         = get_response.get("start_date",           None)
        self.end_date           = get_response.get("end_date",             None)

        self.person_flow        = False
        self.registrant_flow    = False
        self.organisation_flow  = False
        self.aggregate_flow     = get_response.get("is_aggregate",    False)

        self.organisation       = None

        self.requester_uuid     = None
        self.requester_is_admin = None

        self.errors = []

        _, rawkey = RetrieveHSMKey().retrieve_rawkey(filename='audit_db_private_key')
        self.key = nacl.public.PrivateKey(rawkey, encoder=Base64Encoder)
        self.box = nacl.public.SealedBox(self.key) # I hate this but I don't know where else to decrypt

    @property
    def rsa_decrypted(self):
        return self._rsa_decrypted

    @rsa_decrypted.setter
    def rsa_decrypted(self, data):
        self._rsa_decrypted = data
        if not "organisation" in data:
            self.errors.append("Invalid request, organisation field missing from request")
        else:
            self.organisation = data["organisation"]
            if "bsn" in data:
                if "surname" not in data or "date_of_birth" not in data:
                    self.errors.append("Invalid request, can not determine request type (surname or date_of_birth missing)")
                elif "registrant" in data:
                    self.errors.append("Invalid request, can not determine request type (request contains fields for both person and registrant requests)")
            elif "registrant" in data:
                if "bsn" in data or "surname" in data or "date_of_birth" in data:
                    self.errors.append("Invalid request, can not determine request type (request contains fields for both person and registrant requests)")
    @property
    def query_args(self):
        res = {"offset": self.offset}
        res['limit'] = config[self._config_section].getint("pagination_limit", 1000)
        if self.start_date:
            ran = [self.start_date]
            if self.end_date:
                ran.append(self.end_date)
            res["created_at"] = tuple(ran)
        elif self.end_date:
            res["created_at"] = (None, self.end_date)
        if self.aggregate_flow:
            res["organisation"] = self.organisation
        if self.registrant_flow:
            res['user_email'] = self.registrant
            res['allowed_admin_view'] = True
            return [res]
        if self.person_flow:
            res['bsn_external'] = self.personhash()
            return [res]
        if self.organisation_flow:
            res['allowed_admin_view'] = True
            return [res]
        self.errors.append("Unsupported request flow")
        raise NotImplementedError("Unsupported request flow")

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

    @property
    def ec_decrypted(self):
        return self._ec_decrypted

    def personhash(self):
        if (not self.bsn) or (not self.date_of_birth) or (not self.surname):
            self.errors.append("Failed to calculate hash, missing required data")
            raise ValueError("Failed to calculate hash, missing required data")
        return compute_identity_hash(self.bsn, self.date_of_birth, self.surname)

    @ec_decrypted.setter
    def ec_decrypted(self, data):
        self._ec_decrypted = data
        bsn = data.get("bsn", None)
        registrant = data.get("registrant", None)
        self.organisation = data.get("organisation", None)

        if bsn:
            self.person_flow = True
        elif registrant:
            self.registrant_flow = True
        elif self.organisation:
            self.organisation_flow = True
            self.aggregate_flow = True
        else:
            self.errors.append("Unsupported request flow")

    def check_registrant_exists(self, connection, registrant):
        logging.debug("Permission check for registrant %s", registrant)
        query = "SELECT external_id, is_admin FROM public.registrants WHERE email = %s AND active = true"  # nosec
        values = [registrant]
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, values)
                data = cursor.fetchall()
                if len(data) != 1:
                    connection.commit()
                    return False
                self.requester_uuid = data[0][0] # One result (0) column external_id (0)
                self.requester_is_admin = data[0][1] # One result (0) column is_admin (1)
            connection.commit()
        except Exception as error:
            connection.rollback()
            self.errors.append('failed to check permissions for registrant')
            raise Exception('ERROR: failed to check permissions for registrant') from error
        return True

    def check_permission(self, connection):
        try:
            if self.person_flow or self.organisation_flow:
                (allowed, reason) = self.check_permission_person(connection)
            elif self.registrant_flow:
                (allowed, reason) = self.check_permission_registrant(connection)
            else:
                raise NotImplementedError("Unsupported request flow")
        except Exception as ex:
            self.errors.append(str(ex))
            raise ex
        if not allowed:
            self.errors.append(reason)
        return allowed, reason

    def check_permission_person(self, connection):
        return self.check_permission_organisation(connection, self.requester)

    def check_permission_organisation(self, connection, requester):
        logging.debug("Permissions check for organisation with requester %s", requester)
        query = """SELECT a.organisation FROM public.administrators a, public.registrants r
            WHERE a.email = r.email AND r.external_id =
            (SELECT created_by FROM public.registrants WHERE email = %s);"""
        values = [requester]
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, values)
                resp = cursor.fetchone()
                if not resp:
                    return False, "No organisation found for requester"
                org = resp[0]
                if org != self.organisation:
                    return False, "Mismatching organisation for requester and person"
        except Exception as error:
            connection.rollback()
            raise Exception('ERROR: failed to check permissions for organisation') from error
        return True, None # No real check here

    def check_permission_registrant(self, connection):
        if not isinstance(self.requester, str):
            raise ValueError("No requester provided in request")
        if not self.check_registrant_exists(connection, self.requester):
            return False, "Access denied, non-existant requester"
        registrants = self.registrant
        if isinstance(registrants, str):
            registrants = [registrants]
        if isinstance(registrants, list):
            children = self.get_children_of_requester(connection)
            for registrant in registrants:
                if registrant != self.requester and not registrant in children:
                    return False, "Permission denied, one of the requested registrants is not a child of the requester"
        else:
            raise Exception("No registrant provided in registration")
        return True, None

    def list_of_rows(self):
        result = []
        for row in self.rows:
            result.append(row.uuid)
        return result

    # Post result
    def as_dict(self): #pylint: disable=too-many-branches
        result = []
        count = 0
        aggregate = {}
        if self.aggregate_flow:
            for row in self.rows:
                email = row.get("user_email", None)
                if email not in aggregate:
                    aggregate[email] = {}
                event_code = row.get("event_code", None)
                if event_code not in aggregate[email]:
                    aggregate[email][event_code] = {}
                action_code = row.get("action_code", None)
                group_count = row.get("grouped_count", None)
                aggregate[email][event_code][action_code] = {
                    "count"       : group_count,
                    "failed_count": row.get("failed_count",  None)
                }
                if group_count:
                    count += group_count
        else:
            for row in self.rows:
                event_code = row.get("event_code", None)
                if event_code not in aggregate:
                    aggregate[event_code] = {}
                action_code = row.get("action_code", None)
                if action_code not in aggregate[event_code]:
                    aggregate[event_code][action_code] = {
                        "count": 0,
                        "failed_count": 0
                    }
                aggregate[event_code][action_code]["count"] += 1
                failed = row.get("failed", None)
                if failed is not False:
                    aggregate[event_code][action_code]["failed_count"] += 1

                result_row = {
                    "id"           :               row.uuid                     ,
                    "user_email"   :               row.get("user_email",   None),
                    "bsn_external" :               row.get("bsn_external", None),
                    "event_code"   :               event_code                   ,
                    "action_code"  :               action_code                  ,
                    "created_at"   :               row.get("created_at",   None),
                    "failed"       :               failed                       ,
                    "request"      : self._decrypt(row.get("request",      None))
                }
                try:
                    result_row["request"] = json.loads(result_row["request"])
                except json.JSONDecodeError:
                    pass
                full_count = row.get("full_count", None)
                if not count and full_count:
                    count = full_count
                result.append(result_row)
        if self.rows and not count:
            count = len(self.rows)
        request_type = "unknown"
        if self.registrant_flow:
            request_type = "registrant"
        elif self.person_flow:
            request_type = "person"
        elif self.organisation_flow:
            request_type = "organisation"
        return {
            "count": count,
            "result": result,
            "aggregate": aggregate,
            "type": request_type
        }

    def as_json(self):
        is_failed = bool(self.errors)
        if is_failed:
            data = {
                "count": 0,
                "errors": self.errors
            }
        else:
            data = self.as_dict() # Get the result
        key = nacl.public.PublicKey(self.public_key, encoder=Base64Encoder)
        data = self._encrypt(jsonexport.dumps(data), key) # Encrypt the result
        return jsonexport.dumps({
            "id": self.uuid,
            "payload": data,
            'is_failed': is_failed
        }) # Return the result as JSON string

    def _encrypt(self, payload, key):
        box = nacl.public.SealedBox(key)
        enc_data = box.encrypt(payload.encode(), encoder=HexEncoder)
        return enc_data.decode("utf-8")

    def _decrypt(self, value):
        return self.box.decrypt(value.encode(), encoder=HexEncoder).decode()

    def get_children_of_requester(self, connection):
        if not self.requester_is_admin:
            return [] # If the requester isn't an admin then there won't be any children
        query = "SELECT email FROM public.registrants WHERE created_by = %s AND is_admin = false" # nosec
        values = [self.requester_uuid]
        result = []
        try:
            with connection.cursor() as cursor:
                cursor.execute(query, values)
                for record in cursor.fetchall():
                    result.append(record[0])
            connection.commit()
        except Exception as error:
            connection.rollback()
            raise Exception('ERROR: failed to get children of requester') from error
        return result # List of email addresses

    def aggregate_ids(self, row_bsn):
        ids = []
        for local_row in self.rows:
            if (row_bsn == local_row.bsn_external) and local_row.request_id is not None:
                ids.append(local_row.request_id)
        return ids

    def sql_data(self, row):
        """Data to log to database"""
        id_hash = row.bsn_external
        if self.aggregate_flow:
            if self.registrant_flow:
                event_code = "020012"
                activity = "Inzage aggregaat-data door behandelaar"
                activity_text = "Behandelaar ziet geaggregeerde logs in"
                access_control = "TTTF"
                admin_access = True
                if self.role == "07":
                    access_control = "TFFT"
            elif self.organisation_flow:
                event_code = "020013"
                activity = "Inzage dossier door verantwoordelijke"
                activity_text = "Administrator ziet geaggregeerde logs in"
                access_control = "TTTF"
                admin_access = True
            else:
                self.errors.append("Unsupported request flow")
                raise NotImplementedError("Unsupported request flow")
            data = {
                'orig_request': self.orig_request,
                'filters': self.query_args,
                'max_id': row.max_id
            }
            id_hash = None
        else:
            if self.person_flow:
                event_code = "020001"
                activity = "Inzage dossier door gevaccineerde"
                activity_text = "Persoonlijke data inzien"
                access_control = "TFTF"
                admin_access = False
            elif self.registrant_flow:
                event_code = "020002" # Inzage-moment-nivo 2
                activity = "Inzage dossier door direct behandelaar"
                activity_text = "Behandelaar ziet eigen logs in"
                access_control = "TTTF"
                admin_access = True
                if row.user_email != self.requester:
                    event_code = "020003" # Inzage-moment-nivo 3
                    activity = "Inzage dossier door verantwoordelijke"
                    activity_text = "Administrator ziet logs van behandelaar in"
                    if self.role == "07":
                        access_control = "TFFT"
            else:
                self.errors.append("Unsupported request flow")
                raise NotImplementedError("Unsupported request flow")
            data = {
                'orig_request': self.orig_request,
                'hash': id_hash,
                'found_ids': []
            }

        oid = config['main']['oid']

        request = {
            "relation": "Geen",
            "user": self.requester,
            "activity_code": "{},Harrie-5,{},'{}'".format(oid, event_code, activity),
            "activity": activity_text,
            "user_role": self.role,
            "source": "prod/harrie-5",
            "authorization": "DigiD/uzi-pas/client-cert",
            "consent_profile": "Geen bijzonderheden",
            "access_control": access_control,
            "data": data
        }

        data = {
            "user_email": self.requester,
            "request": request,
            "bsn_external": id_hash,
            "event_code": event_code,
            "action_code": "READ",
            "allowed_admin_view": admin_access,
            "failed": bool(self.errors)
        }
        return data

    def write_sql(self):
        if self.aggregate_flow:
            return self.write_sql_aggregate()
        if self.person_flow:
            return self.write_sql_person()
        if self.registrant_flow:
            return self.write_sql_registrant()
        self.errors.append("Unsupported request flow")
        raise NotImplementedError("Unsupported request flow")

    def write_sql_person(self):
        if not self.rows:
            dic = {
                "bsn_external": self.personhash(),
            }
            row = AuditRow(uuid4(), queue.Queue(), dic)
            ids = []
        else:
            row = self.rows[0] # The row specific data is all the same here anyway
            ids = self.aggregate_ids(row.bsn_external)
        data = self.sql_data(row)
        data['request']['data']['found_ids'] = ids
        data['request'] = self._encrypt(json.dumps(data['request']), self.key.public_key)
        sql = "INSERT INTO audit_trails ({}) VALUES ({})".format(", ".join(data.keys()), #nosec
            ", ".join(['%s'] * len(data)))
        return sql, list(data.values())

    def write_sql_aggregate(self):
        if not self.rows:
            row = AuditRow(uuid4(), queue.Queue(), {})
            data = self.sql_data(row)
        else:
            data = self.sql_data(self.rows[0])
        data['request'] = self._encrypt(json.dumps(data['request']), self.key.public_key)
        sql = "INSERT INTO audit_trails ({}) VALUES ({})".format(", ".join(data.keys()), #nosec
                ", ".join(['%s'] * len(data)))
        return sql, list(data.values())

    def write_sql_registrant(self):
        """Log one search entry per person accessed"""
        hash_map = {}
        data = []
        keys = []
        if self.rows:
            for row in self.rows:
                id_hash = row.bsn_external
                if id_hash is not None:
                    if id_hash not in hash_map:
                        values = self.sql_data(row)
                        hash_map[id_hash] = values
                        if not keys:
                            keys = values.keys()
                    hash_map[id_hash]['request']['data']['found_ids'].append(row.uuid)
            for block in hash_map.values():
                block['request'] = self._encrypt(json.dumps(block['request']), self.key.public_key)
                data.extend(block.values())
            sql = "INSERT INTO audit_trails ({}) VALUES ".format(", ".join(keys)) #nosec
            j = len(hash_map)
            for i in range(0, j):
                sql += "({})".format(", ".join(['%s'] * len(keys)))
                if i != j - 1:
                    sql += ","
        else:
            row = AuditRow(uuid4(), queue.Queue(), {})
            data = self.sql_data(row)
            data['request'] = self._encrypt(json.dumps(data['request']), self.key.public_key)
            sql = "INSERT INTO audit_trails ({}) VALUES ({})".format(", ".join(data.keys()), #nosec
            ", ".join(['%s'] * len(data)))
            data = list(data.values())
        return sql, data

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
