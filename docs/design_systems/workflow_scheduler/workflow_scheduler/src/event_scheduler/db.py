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
SERVICE_ISOLATION_LEVEL = psycopg.IsolationLevel.READ_COMMITTED
# below will fail a few regression tests that we base our concurrency protocols on. 
#   Specifically the snapshot guarantees
# SERVICE_ISOLATION_LEVEL = psycopg.IsolationLevel.REPEATABLE_READ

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
        conn.isolation_level = SERVICE_ISOLATION_LEVEL
        yield conn