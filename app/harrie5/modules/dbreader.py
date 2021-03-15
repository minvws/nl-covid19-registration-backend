from typing import Union
import queue
import logging
from app.harrie5.model import DatabaseRow, DatabaseQuery, DatabaseCollection
from app.harrie5.modules.thread import DBThread

class DatabaseReaderSingle(DBThread):
    def __init__(self, cls: DatabaseRow,
                 error_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None] = None,
                 query_args: list = ()):
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.query_args = query_args
        self.start()

    def run(self):
        try:
            with self.connection.cursor() as cursor:
                query = self.cls.sql(*self.query_args)
                logging.debug("Query: %s", query)
                cursor.execute(query)
                for row_data in cursor.fetchall():
                    row = self.cls.get_dict(row_data)
                    uuid = row.pop(self.cls.uuid_field)
                    message = self.cls(uuid, self.error_queue, row)
                    logging.debug('Created msg#%s', uuid)
                    self.out_queue.put(message)
            self.connection.commit()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: Failed to select') from error
        self.out_queue.put("stop")

class DatabaseReader(DBThread):
    def __init__(self,
                 cls: Union[DatabaseRow, DatabaseCollection],
                 error_queue: Union[queue.Queue, None],
                 in_queue: Union[queue.Queue, None] = None,
                 result_queue: Union[queue.Queue, None] = None,
                 collection_queue: Union[queue.Queue, None] = None,
                 row_error_queue: Union[queue.Queue, None] = None):
        super().__init__(in_queue=in_queue,set_finished=False)
        self.error_queue = error_queue
        self.result_queue = result_queue
        self.collection_queue = collection_queue
        self.row_error_queue = row_error_queue if row_error_queue else error_queue
        self.cls = cls

        if collection_queue:
            if isinstance(cls, DatabaseCollection):
                raise Exception("Expected class to be a derrivative of the collection model")
            if (not hasattr(cls, "row_class")) or (not cls.row_class):
                raise Exception("Expected a row class to be defined in the collection object")
            self.collection_cls = cls
            self.cls = cls.row_class
        else:
            self.collection_cls = None

        self.start()

    def process(self, request: DatabaseQuery):
        try:
            with self.connection.cursor() as cursor:
                query_args = request.query_args
                (query, values) = self.cls.sql(*query_args)
                #logging.debug("Query: %s, Values: %s", query, values)
                cursor.execute(query, values)
                rows = []
                for row_data in cursor.fetchall():
                    row = self.cls.get_dict(row_data)
                    uuid = row.pop(self.cls.uuid_field)
                    result = self.cls(
                        uuid,
                        self.row_error_queue,
                        row,
                        request_uuid=request.uuid,
                        collection=(request if self.collection_cls else None)
                    )
                    logging.debug('Created %s#%s', self.cls.__name__, uuid)
                    self.result_queue.put(result)
                    rows.append(result)
                if self.collection_queue:
                    request.rows += rows
                    request.set_finished(self.name)
                    self.collection_queue.put(request)
            self.connection.commit()
        except Exception as error:
            self.connection.rollback()
            raise Exception('ERROR: Failed to select') from error
