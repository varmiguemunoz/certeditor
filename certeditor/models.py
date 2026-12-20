from datetime import datetime
from peewee import (
    CharField,
    AutoField,
    DateTimeField,
    ForeignKeyField,
    Model,
    TextField,
)

from certeditor.database import db


class Base(Model):
    class Meta:
        database = db


class Users(Base):
    id = AutoField()
    name = CharField()

    class Meta:
        table_name = "users"


class FilesPaths(Base):
    id = AutoField()
    path = TextField()
    created_at = DateTimeField(default=datetime.now)
    user = ForeignKeyField(Users, backref="files_paths", on_delete="CASCADE")

    class Meta:
        table_name = "filespaths"


MODELS = [Users, FilesPaths]
