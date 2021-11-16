import queue
from app.harrie5.config import config
from app.harrie5.utils import jsonexport
from .apijsonget import ApiJsonGet
from .apijsonpost import ApiJsonPost
from .databaserow import DatabaseRow


class RegistrantRequest(ApiJsonGet, ApiJsonPost):
    # Common
    _config_section = "Registrants"

    # Get request (ApiJsonGet)
    uuid_field = "id" # This field must be in the JSON data returned by harrie-4
    get_endpoint = config[_config_section]['api_registrants_get']

    # Post request (ApiJsonPost)
    post_endpoint = config[_config_section]['api_registrants_post_sync']

    # Database
    table = "public.registrants"

    find_columns = { # Key is column name, value is field name
        "id": "id"
    }

    write_columns = { # Key is column name, value is field name
        "external_id": "uuid",
        "email": "email",
        "is_admin": "is_admin",
        "created_by": "created_by",
        "active": "active"
    }

    # Data
    get_fields = ["email", "is_admin", "created_by", "active"]
    mandatory_get_fields = ["email", "is_admin", "created_by", "active"]

    def find_sql(self):
        sql = "SELECT {} FROM {} WHERE external_id = %s ORDER BY id ASC LIMIT 1".format( # nosec
            ", ".join(list(self.find_columns.keys())),
            self.table
        )
        values = [self.__getattr__("uuid")]
        return sql, values

    def insert_sql(self):
        sql = "INSERT INTO {} ({}) VALUES ({})".format( # nosec
            self.table,
            ", ".join(list(self.write_columns.keys())),
            ', '.join(['%s'] * len(self.write_columns)))
        values = []
        for key in self.write_columns:
            values.append(self.__getattr__(self.write_columns[key]))
        return sql, values

    def update_sql(self, identifier):
        sql = "UPDATE {} SET {} = %s WHERE id = %s".format( # nosec
            self.table,
            " = %s, ".join(list(self.write_columns.keys()))
        )
        values = []
        for key in self.write_columns:
            values.append(self.__getattr__(self.write_columns[key]))
        values.append(identifier)
        return sql, values

    # Init
    def __init__(self, uuid: str, error_queue: queue.Queue, get_response: str, **kwargs):
        super().__init__(uuid, error_queue, get_response, **kwargs)

        self.get_data = {}
        for item in self.__class__.get_fields:
            if not item in get_response: # Check if there are no fields missing from the get response
                if item in self.__class__.mandatory_get_fields:
                    raise Exception("Expected field {} not found in received data".format(item))
                self.get_data[item] = None
            else:
                self.get_data[item] = get_response[item]

    # Attributes
    def __getattr__(self, name: str) -> object:
        if name in self.get_data:
            return self.get_data[name]
        if name == "failed":
            return bool(self.error)
        return super().__getattr__(name)

    # Post result
    def as_dict(self, *args, **kwargs): #pylint: disable=unused-argument
        output = {"id": self.uuid}
        #for item in self.__class__.get_fields:
        #    output[item] = self.__getattr__(item)
        return output

    def as_json(self, *args, **kwargs):
        data = self.as_dict(*args, **kwargs)
        return jsonexport.dumps(data)
