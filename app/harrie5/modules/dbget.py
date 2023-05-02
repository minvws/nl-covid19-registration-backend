import queue
import logging
from typing import Union
from app.harrie5.models.message import Message
from app.harrie5.modules.thread import DBThread


class DBGetConfig:
    def __init__(self, sql_filters: dict = None):
        self.filters = sql_filters if sql_filters else {}

    @property
    def sql(self):
        sql_query = "SELECT external_id, orig_message FROM vaccinations"
        idx = 0
        for column, value in self.filters.items():
            where_filter = self.get_where_filter(column, value)
            if not where_filter:
                continue

            if idx == 0:
                sql_query += " WHERE "
            else:
                sql_query += " AND "

            sql_query += where_filter
            idx += 1

        sql_query += ";"
        return sql_query

    def get_where_filter(self, column, value):
        if value is None:
            return None

        if value == 'null':
            return "{} is null".format(column)
        return "{}='{}'".format(column, value)


class DBGet(DBThread):
    def __init__(
        self,
        cls: Message,
        error_queue: Union[queue.Queue, None],
        out_queue: Union[queue.Queue, None] = None,
        config: DBGetConfig = DBGetConfig(),
    ):
        """Get thread does not have/use in_queue, it retrieves data from
        database
        """
        super().__init__(out_queue=out_queue)
        self.error_queue = error_queue
        self.cls = cls
        self.config = config
        self.start()

    def run(self):
        while not self.stop_event.is_set():
            try:
                sql = self.config.sql
                result = self.db.execute_query(sql)
                for (uuid, payload) in result:
                    logging.debug('Processing msg#%s', uuid)
                    message = self.cls(uuid, self.error_queue, payload=payload)
                    logging.debug('Created msg#%s', uuid)
                    self.put_on_out_queue(message)
            except Exception as error:
                raise Exception('ERROR: Failed to select rows from the vaccinations table') from error

            self.sleep(600)


class DBGetRedo(DBGet):
    def run(self):
        while not self.stop_event.is_set():
            try:
                sql = self.config.sql
                result = self.db.execute_query(sql)
                for (uuid, payload) in result:
                    logging.debug('Processing msg#%s', uuid)
                    message = self.cls(uuid, self.error_queue, payload=payload)
                    logging.debug('Created msg#%s', uuid)
                    self.put_on_out_queue(message)
                while self._out_queue.qsize() > 0:
                    self.sleep(1)
                self.stop_event.set()
            except Exception as error:
                raise Exception('ERROR: Failed to select rows from the vaccinations table') from error
