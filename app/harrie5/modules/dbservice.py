from typing import Union, Tuple, List
import logging
import psycopg2.extras
from app.harrie5.config import config as default_config


class QueryBatch:
    def __init__(self, cursor, query: str, connection):
        self._cursor = cursor
        self.query = query
        self._connection = connection
        self.values = []

    def add_values(self, value_map: Union[Tuple, List]):
        self.values.append(value_map)
        self._cursor.execute(self.query, value_map)

    def commit(self):
        try:
            self._connection.commit()
        except Exception as error:  # pylint: disable=broad-except
            self._connection.rollback()
            raise error

        self._cursor.__exit__()


class DatabaseService:
    def __init__(self, config=default_config):
        self.__connection = None
        self.config = config

    @property
    def _connection(self):
        if self.__connection is None:
            self._connect()
        return self.__connection

    def _connect(self):
        self.__connection = psycopg2.connect(
            **{k: v for k, v in self.config['database'].items() if k not in self.config.defaults()}
        )

    def _create_cursor(self, cursor_type: None = None):
        try:
            return self._connection.cursor(cursor_factory=cursor_type)
        except psycopg2.InterfaceError as error:
            logging.debug(error)
            self._connect()
            return self._connection.cursor(cursor_factory=cursor_type)

    def _execute_with_retry(
        self,
        cursor_type,
        query,
        value_map: Union[Tuple, List] = None,  # pylint: disable=too-many-arguments
        limit: int = None,
    ):
        try:
            with self._create_cursor(cursor_type) as cursor:
                return DatabaseService._execute_with_cursor(self, cursor, query, value_map, limit)
        except psycopg2.InterfaceError as error:
            logging.debug(error)
            self._connect()
            with self._create_cursor(cursor_type) as cursor:
                return DatabaseService._execute_with_cursor(self, cursor, query, value_map, limit)

    def _execute_with_cursor(self, cursor, query, value_map, limit: int = None):  # pylint: disable=too-many-arguments
        cursor.execute(query, value_map)
        fetched = []
        returning = 'RETURNING' in query or query.startswith('SELECT')
        if limit is None and returning:
            fetched = cursor.fetchall()
        elif returning:
            fetched = cursor.fetchmany(limit)

        try:
            self._connection.commit()
        except Exception as error:  # pylint: disable=broad-except
            self._connection.rollback()
            raise error

        return fetched

    def create_batch(self, query: str):
        return QueryBatch(self._connection.cursor(), query, self._connection)

    def execute_batch(self, query_batch: QueryBatch):
        try:
            query_batch.commit()
        except psycopg2.InterfaceError as error:
            logging.debug(error)
            self._connect()
            with self._create_cursor() as cursor:
                for value_map in query_batch.values:
                    cursor.execute(query_batch.query, value_map)
                self._connection.commit()

    def execute_query(self, query: str, *, value_map=None, limit: int = None):
        # None means it will use the default cursor. This is not available through psycopg2.extras
        return self._execute_with_retry(None, query, value_map, limit)

    def execute_query_to_dict(self, query: str, *, value_map=None, limit: int = None):
        return self._execute_with_retry(psycopg2.extras.DictCursor, query, value_map, limit)

    def execute_query_to_real_dict(self, query: str, *, value_map=None, limit: int = None):
        return self._execute_with_retry(psycopg2.extras.RealDictCursor, query, value_map, limit)
