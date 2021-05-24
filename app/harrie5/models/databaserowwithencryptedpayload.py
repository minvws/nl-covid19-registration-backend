import queue
from .databaserow import DatabaseRow


class DatabaseRowWithEncryptedPayload(DatabaseRow):
    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, row, **kwargs)
        self.encrypted_fields = kwargs['encrypted_fields'] if 'encrypted_fields' in kwargs else []
        self.decrypted = kwargs['decrypted'] if 'decrypted' in kwargs else None
        self.payload = self.row['payload']
        del row['payload']

    def __getattr__(self, name: str) -> object:
        if self.decrypted is not None:
            if name in self.decrypted:
                return self.decrypted[name]
        try:
            return super().__getattr__(name)
        except AttributeError:
            pass
        if self.payload is not None:
            if name in self.payload:
                return self.payload[name]
        raise AttributeError('Property {} not found on {}'.format(name, self.__class__.__name__))
