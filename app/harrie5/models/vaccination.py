from datetime import datetime
import json
from .message import Message


class Vaccination(Message):
    _config_section = "Vaccination"

    def query_log_error(self):
        query = (
            'INSERT INTO failed_registrations'
            '(external_id, failed_at, source, error, exception, payload)'
            'VALUES (%s, %s, %s, %s, %s, %s)'
        )
        values = [
            self.uuid,
            datetime.now(),
            self.stage,
            self.error,
            self.exception,
            json.dumps(self.payload),
        ]
        return query, values
