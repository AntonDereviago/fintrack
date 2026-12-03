import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL

def get_database_url() -> URL:
    load_dotenv()
    host = os.environ["DB_HOST"]
    port = int(os.environ["DB_PORT"])
    url = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=host,
    port=port,
    database=os.environ["DB_NAME"]
)
    return url 