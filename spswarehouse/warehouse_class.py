"""
The Warehouse class, without a connection. This module must not import credentials.py or
anything that needs it, because spswarehouse_airflow uses the class with Airflow connections.
"""
import os
import pandas
import random
import string

from sqlalchemy import inspect, MetaData, Table, text
from snowflake.sqlalchemy import VARIANT

from .config import DEFAULT_BATCH_SIZE, DEFAULT_ENCODING
from .table_utils import renamer, sanitize_columns_for_upload

def describe(table):
    for c in table.columns:
        tipe = c.type
        if isinstance(tipe, VARIANT):
             tipe = 'VARIANT'
        print('{}: {}'.format(c.name, tipe))

class WarehouseClass:
    """
    This class is an abstraction that allows you to connect to the Snowflake Warehouse.
    It has several methods that allow for easy access to the warehouse.
    -- execute: run some arbitrary SQL in the warehouse. totally safe!
    -- read_sql: execute a SELECT statement and return results as a pandas.DataFrame
    -- reflect: return a SQLAlchemy Table object containing metadata about the table

    This class also has a couple of SQLAlchemy-based instance variables
    - engine: contains information about how to connect to the warehouse
    - insp: a SQLAlchemy inspector object that lets query metadata about the warehouse
            e.g., Snowflake.insp.get_table_names('wild_west')
    """
    def __init__(self, engine, default_schema=None):
        self.engine = engine
        # The schema reflect() uses when none is given
        self.default_schema = default_schema
        self.meta = MetaData()
        self._insp = None
        self._conn = None
        self.loaded_tables = {}   # dictionary of Table objects keyed by "schema.table_name"

    @property
    def insp(self):
        if self._insp is None:
            # Inspector.from_engine() is deprecated in SQLAlchemy 2
            self._insp = inspect(self.engine)
        return self._insp

    @property
    def conn(self):
        if self._conn is None:
            self._conn = self.engine.connect()
        return self._conn

    def close(self):
        # Only close a connection that was opened, rather than opening one to close it
        if self._conn is not None:
            self._conn.close()
            self._conn = None
    
    # caller is responsible for closing the connection when done
    def execute(self, sql):
        """
        execute: SQL statement -> (connection, proxy)

        Running the execute method sends the SQL string to the warehouse using
        this object's connection object, and commits the statement.

        No value is returned.
        """
        self.conn.execute(text(sql))
        self.conn.commit()

    def read_sql(self, sql):
        """
        read_sql: 'SELECT ...' -> pandas.DataFrame
        read_sql: SQLAlchemy select object -> pandas.DataFrame

        The warehouse read_sql method is a minimalist wrapper around the pandas.read_sql
        method. The sole argument to this method can either be a string (typically a SELECT statement)
        or an object constructed using SQLAlchemy's select method.
        """
        return pandas.read_sql(sql, self.engine)

    def reflect(self, table_or_view, schema=None):
        """
        reflect: table name, schema name (optional) -> SQLAlchemy Table object
        reflect: view name,  schema name (optional) -> SQLAlchemy Table object

        The reflect method is useful to grab the underlying metadata for a table in the warehouse.
        Using the returned value, you can print out the column names and types using the describe method.

        Note that if the table or view name has a '.' in it, then this method will try to infer the schema name
        and ignore the passed in argument

        t_table = Snowflake.reflect('users', schema='staging_scrapes')
        describe(t_table)
        """
        if schema is None:
            schema = self.default_schema

        name_with_schema = '{schema}.{table_or_view}'.format(
            schema=schema,
            table_or_view=table_or_view
        )

        # if it's already been loaded, why bother loading it again? just return it
        table = self.loaded_tables.get(name_with_schema, None)
        if table is not None:
            return table

        table = Table(table_or_view, self.meta, autoload_with=self.engine, schema=schema)

        # sets the column names explicitly on the instance so that tab-completion is easy
        for c in table.columns:
            setattr(table, 'c_{}'.format(c.name), c)

        # save so we don't have to load it again later
        self.loaded_tables[name_with_schema] = table

        return table

    def upload_df(
        self,
        table,
        schema,
        dataframe,
        start_index=0,
        end_index=None,
        batch_size=DEFAULT_BATCH_SIZE,
        force_string=False,
    ):

        if force_string:
            dataframe = dataframe.astype(str)
        
        if end_index is None:
            end_index = len(dataframe)

        dataframe = sanitize_columns_for_upload(dataframe)
        dataframe = dataframe.rename(columns=renamer())
    
        print(str(end_index - start_index) + ' rows to insert')
    
        current_index = start_index
        while current_index < end_index:
            stop_index = min(current_index + batch_size, end_index)
            print(f'loading records {current_index} to {stop_index-1}')
            dataframe[current_index:stop_index].to_sql(
                name=table,
                con=self.engine,
                schema=schema,
                if_exists='append',
                index=False,
                method='multi',
            )
            current_index = stop_index

        print(f"Data inserted to {schema}.{table} successfully")
    
    def upload_google_drive_csv(
        self,
        table,
        schema,
        google_drive_id,
        start_index=0,
        end_index=None,
        batch_size=DEFAULT_BATCH_SIZE,
        encoding=DEFAULT_ENCODING,
        force_string=False,
        sep=",",
    ):
        # Imported here because googledrive.py needs credentials.py
        from .googledrive import GoogleDrive

        letters = string.ascii_letters
        filename = ''.join(random.choice(letters) for i in range(10)) + '.csv'
        tempFile = GoogleDrive.CreateFile({'id': google_drive_id})
        tempFile.GetContentFile(filename)
        try:
            if force_string:
                df = pandas.read_csv(filename, encoding=encoding, dtype=str, sep=sep)
            else:
                df = pandas.read_csv(filename, encoding=encoding, sep=sep)
            os.remove(filename)
        except Exception as error:
            raise error

        #  Pass force_string=False, since we've already handled force_string here
        self.upload_df(table, schema, df, start_index, end_index, batch_size, force_string=False)

    
    def upload_google_sheet(
        self,
        table,
        schema,
        google_sheet,
        start_index=0,
        end_index=None,
        batch_size=DEFAULT_BATCH_SIZE,
        encoding=DEFAULT_ENCODING,
        force_string=False,
    ):
        if force_string:
            google_sheet_values = google_sheet.get_all_values()
            df = pandas.DataFrame(google_sheet_values[1:], columns=google_sheet_values[0])
        else:
            df = pandas.DataFrame(google_sheet.get_all_records())

        #  Pass force_string=False, since we've already handled force_string here
        self.upload_df(table, schema, df, start_index, end_index, batch_size, force_string=False)
        
    def upload_local_csv(
        self,
        table,
        schema,
        csv_filename,
        start_index=0,
        end_index=None,
        batch_size=DEFAULT_BATCH_SIZE,
        encoding=DEFAULT_ENCODING,
        force_string=False,
        sep=",",
    ):
        if force_string:
            df = pandas.read_csv(csv_filename, encoding=encoding, dtype=str, sep=sep)
        else:
            df = pandas.read_csv(csv_filename, encoding=encoding, sep=sep)

        #  Pass force_string=False, since we've already handled force_string here
        self.upload_df(table, schema, df, start_index, end_index, batch_size, force_string=False)
