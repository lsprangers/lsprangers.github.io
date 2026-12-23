
from importlib.resources import files


def load_sql(filename: str) -> str:
    return (
       files("event_scheduler")
       .joinpath("sql")
       .joinpath(filename)
       .read_text()
    )
