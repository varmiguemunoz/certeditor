from certeditor import domain
from certeditor.database import db
from certeditor.models import FilesPaths, Users
from contextlib import contextmanager


# getattr Permite acceder dinamicamente a un atributo de un objeto
# **filters permite recibir una cantidad variable de argumnetos con nombre
class SQLiteRepository:

    @contextmanager
    def unit_of_work(self):
        with db.connection_context():
            with db.atomic():
                yield self  # Protege las transaccion, si algo falla lo revierte

    def __consult(self, table, domain_model, fields, **filters):
        with db.connection_context():

            query = table.select()

            for field, value in filters.items():
                query = query.where(getattr(table, field) == value)

            row = query.first()

            if row is None:
                return None

            data = {field: getattr(row, field) for field in fields}

            return domain_model(**data)

    def __insert(self, table, **data):
        with self.unit_of_work():
            row = table.create(**data)
            return row.id

    def get_user(self):
        return self.__consult(Users, domain.Users, ["id", "name"])

    def get_files_path(self):
        return self.__consult(
            FilesPaths, domain.FilesPaths, ["id", "path", "created_at"]
        )

    def save_user(self, name):
        user = self.get_user()
        if user is None:
            return self.__insert(Users, name=name)
        with self.unit_of_work():
            Users.update(name=name).where(Users.id == user.id).execute()
        return user.id

    def save_files_path(self, path, user_id):
        folder = self.get_files_path()
        if folder is None:
            return self.__insert(FilesPaths, path=path, user=user_id)
        with self.unit_of_work():
            FilesPaths.update(path=path).where(FilesPaths.id == folder.id).execute()
        return folder.id
