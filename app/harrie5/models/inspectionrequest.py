import queue
import logging
import nacl.secret
import nacl.utils
import nacl.hash
from nacl.encoding import Base64Encoder
from .databaserowwithencryptedpayload import DatabaseRowWithEncryptedPayload
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from .inspectionrow import InspectionRow
from .databaselogentry import DatabaseLogEntry
from .databasecollection import DatabaseCollection
from app.harrie5.config import config
from app.harrie5.utils import jsonexport


class InspectionRequest(ApiJsonGet, ApiJsonPost, DatabaseLogEntry, DatabaseCollection):
    # Common
    _config_section = "Inspections"

    # Get request (ApiJsonGet)
    uuid_field = "id" # This field must be in the JSON data returned by harrie-4
    get_endpoint = config[_config_section]['api_inspections']

    # Post request (ApiJsonPost)
    post_endpoint = config[_config_section]['api_inspections'] + "/{}"

    # Log to db (DatabaseLogEntry)
    write_table = "public.inspections"
    write_columns = {"external_id": "uuid", "payload": "encrypted_payload", "exported_vaccinations": "list_of_rows", "failed": "failed"}

    # Data
    get_fields = ["created_at", "reason", "requester", "public_key"]
    mandatory_get_fields = ["requester"]
    get_data = {}
    request_fields = ["bsn", "vaccine_name", "lot_number", "vaccination_range", "first_vaccination", "second_vaccination"]
    request_filters = {}
    request_modifiers = []

    def list_of_rows(self):
        result = []
        for row in self.rows:
            result.append(row.uuid)
        return result

    def write_sql(self):
        sql = "INSERT INTO {} ({}) VALUES ({})".format( # nosec
            self.write_table,
            ", ".join(list(self.write_columns.keys())),
            ', '.join(['%s'] * len(self.write_columns)))
        values = []
        for key in self.write_columns:
            if self.write_columns[key] == "uuid":
                values.append(self.uuid)
            else:
                values.append(self.__getattr__(self.write_columns[key]))
        return sql, values

    # Collection (DatabaseCollection)
    row_class = InspectionRow

    # Init
    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, get_response, **kwargs)

        try:
            config: dict = self.__class__.config
            self.allow_plain_text = ("allow_plain_text" in config) and (config['allow_plain_text'] == "1")
            self.allow_all_registrants = ("allow_all_registrants" in config) and (config['allow_all_registrants'] == "1")

            for item in self.__class__.get_fields:
                if not item in get_response: # Check if there are no fields missing from the get response
                    if item in self.__class__.mandatory_get_fields:
                        raise Exception("Expected field {} not found in received data".format(item))
                    self.get_data[item] = None
                else:
                    self.get_data[item] = get_response[item]

            if not "request" in get_response:
                raise Exception("Request object not found in received data")

            if (not self.allow_plain_text) and (not "public_key" in get_response):
                raise Exception("Supplying a public key to encrypt against is mandatory")

            for item in self.get_response["request"]:
                if (not item in self.request_fields) and (not item == "filters") and (not item == "modifiers"): # Check if there are no unknown fields in the request
                    raise Exception("Unknown field {} found in request".format(item))

            if "filters" in self.get_response["request"]:
                self.request_filters = self.get_response["request"]["filters"]
                if not isinstance(self.request_filters, dict):
                    raise Exception("Expected the filters parameter of the request to be an object")

            if (not self.allow_all_registrants) and (not "registrant" in self.request_filters):
                raise Exception("Providing a (list of) registrants as part of the filter is mandatory")

            if "modifiers" in self.get_response["request"]:
                self.request_modifiers = self.get_response["request"]["modifiers"]
                if not isinstance(self.request_modifiers, list):
                    raise Exception("Expected the modifiers parameter of the request to be an array")

            self.sql_filters, self.enc_filters = self.__class__.row_class.validate_filters(self.request_filters)

            self.query_args = [self.sql_filters]  # (DatabaseQuery, via DatabaseCollection)

            keyfile = self.__class__.config['encrypt_key_file']
            try:
                with open(keyfile, 'r') as infile:
                    self.db_key = infile.read().strip()
            except IOError as error:
                raise Exception('Fatal: encrypt_key file could not be read. Aborting.') from error
        except Exception as error:
            self.error = str(error)
    # Attributes
    def __getattr__(self, name: str) -> object:
        if name == "payload":
            return self.as_json(include_request = True, public_key = None)
        if name == "encrypted_payload":
            return self.as_json(include_request = True, public_key = self.db_key)
        if name == "list_of_rows":
            return self.list_of_rows()
        if name == "failed":
            return bool(self.error)
        if name in self.get_data:
            return self.get_data[name]
        return super().__getattr__(name)

    # Post result
    def as_dict(self, *args, **kwargs):
        output = {"id": self.uuid}
        if not self.error:
            export_private = "showprivate" in self.request_modifiers
            count = 0
            exported_rows = None
            if ("show" in self.request_modifiers) or ("showprivate" in self.request_modifiers):
                exported_rows = {}
                for row in self.rows:
                    if row.passes_filter: # Only export rows which pass the filter that checks for the content of the encrypted fields (see filter function in InspectionRow)
                        exported_rows[getattr(row, "uuid")] = row.as_dict(export_private)
                        count+=1
            else:
                exported_rows = []
                for row in self.rows:
                    if row.passes_filter: # Only export rows which pass the filter that checks for the content of the encrypted fields (see filter function in InspectionRow)
                        exported_rows.append(getattr(row, "uuid"))
                        count+=1
            output["payload"] = {"count": count}
            if exported_rows:
                output["payload"]["result"] = exported_rows
            if self.notification:
                output['notification'] = self.notification
            if ("include_request" in kwargs) and kwargs["include_request"]: # Only enabled when logging to the harrie-5 database
                output["request"] = self.get_response
        else:
            output["error"] = self.error
        return output

    def as_json(self, *args, **kwargs):
        data = self.as_dict(*args, **kwargs)
        public_key = kwargs["public_key"] if "public_key" in kwargs else (self.get_data["public_key"] if "public_key" in self.get_data else None)
        if public_key:
            if "payload" in data:
                data["payload"] = self._encrypt(jsonexport.dumps(data["payload"]), public_key)
            if "request" in data:
                data["request"] = self._encrypt(jsonexport.dumps(data["request"]), public_key)
        elif self.allow_plain_text:
            logging.warning("Exported unencrypted response for inspection request %s", self.uuid)
        return jsonexport.dumps(data)

    def _encrypt(self, payload, key):
        box = nacl.secret.SecretBox(key.encode("utf-8"), encoder=Base64Encoder)
        nonce = nacl.utils.random(nacl.secret.SecretBox.NONCE_SIZE)
        enc_data = box.encrypt(payload.encode("utf-8"), nonce, encoder=Base64Encoder)
        nonce = enc_data.nonce.decode()
        ctext = enc_data.ciphertext.decode()
        return {"nonce": nonce, "ctext": ctext}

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

    def check_permission_registrant(self, connection, registrant):
        logging.debug("Permission check for registrant {}".format(registrant))
        query = "SELECT external_id, is_admin FROM public.registrants WHERE email = %s AND active = true AND permission_inspections = true AND (permission_inspections_until is null OR NOW() < permission_inspections_until)"  # nosec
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
            raise Exception('ERROR: failed to check permissions for registrant') from error
        return True

    def check_permission(self, connection):
        if self.allow_all_registrants:
            logging.warning("Permission check bypassed by configuration setting \"allow_all_registrants\"")
            return True, None
        if not self.check_permission_registrant(connection, self.requester):
            return False, "Permission check failed because the registrant isn't permitted to execute inspection requests"
        registrants = self.request_filters['registrant']
        if isinstance(registrants, str):
            registrants = [registrants]
        if isinstance(registrants, list):
            children = self.get_children_of_requester(connection)
            for registrant in registrants:
                if registrant != self.requester:
                    if not registrant in children:
                        return False, "Permission check failed because one of the requested registrants is not a child of the requester"
        else:
            raise Exception("Type of registrants filter must be string or list")
        return True, None
