from pathlib import Path
from peewee import SqliteDatabase

FOLDER_DATA = Path.home() / ".certeditor"
DB_PATH = Path(FOLDER_DATA / "certeditor.db")

db = SqliteDatabase(str(DB_PATH), pragmas={"foreign_keys": 1})


def create_db(models):
    FOLDER_DATA.mkdir(parents=True, exist_ok=True)
    with db.connection_context():
        db.create_tables(models)
