from contextlib import contextmanager
from importlib.resources import files
import os 

import psycopg
from pyhocon import ConfigFactory


config_path = (
    files("event_scheduler")
    .joinpath("reference")
    .joinpath("reference.conf")
)

config = ConfigFactory.parse_string(config_path.read_text())
database = config.get_config("database")


@contextmanager
def get_connection():
    # context automatically commits on successful exit 
    #   and rolls back if an exception occurs
    with psycopg.connect(
        host=database.get_string("host"),
        port=database.get_int("port"),
        dbname=os.environ.get("DB_NAME", database.get_string("name")),
        user=database.get_string("user"),
        password=os.environ["DB_PASSWORD"],
        autocommit=False,
    ) as conn:
        conn.isolation_level = psycopg.IsolationLevel.READ_COMMITTED
        yield conn