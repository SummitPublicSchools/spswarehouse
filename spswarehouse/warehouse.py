try:
    from .credentials import snowflake_config
except ModuleNotFoundError:
    print("No credentials file found in spswarehouse. This could cause issues.")

from sqlalchemy import create_engine

from .warehouse_class import WarehouseClass, describe

Warehouse = WarehouseClass(
    create_engine(
        'snowflake://{user}:{password}@{account}/{db}/{schema}?warehouse={warehouse}'.format(
            user=snowflake_config['user'],
            password=snowflake_config['password'],
            account=snowflake_config['account'],
            db=snowflake_config['db'],
            schema=snowflake_config['schema'],
            warehouse=snowflake_config['warehouse']),
        pool_size=1
    ),
    default_schema=snowflake_config['schema'],
)
