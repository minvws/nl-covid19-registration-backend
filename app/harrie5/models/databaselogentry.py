from .model import Model


class DatabaseLogEntry(Model):
    write_table = None
    write_columns = {}

    def write_sql(self):
        raise Exception("No write SQL statement defined")
