import queue
from .model import Model


class DatabaseRow(Model):
    def __init__(self, uuid: str, error_queue: queue.Queue, row: dict, **kwargs):
        super().__init__(uuid, error_queue, **kwargs)
        self.row = row
        self.table_columns = ["external_id"]
        self.skip_export = ["external_id"]
        self.collection = kwargs['collection'] if 'collection' in kwargs else None

    @classmethod
    def sql(cls, *args):
        raise Exception("No query defined in model")

    @classmethod
    def get_dict(cls, row_data):
        return row_data

    def as_dict(self):
        skip_export = self.__class__.skip_export
        data = {}
        for item in self.row:
            if not item in skip_export:
                data[item] = self.row[item]
        return data

    def get(self, name: str, default) -> object:
        try:
            return self.__getattr__(name)
        except AttributeError:
            return default

    def __getattr__(self, name: str) -> object:
        if (self.row is not None) and (name in self.row):
            return self.row[name]
        return super().__getattr__(name)
