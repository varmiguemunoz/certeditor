from dataclasses import dataclass
from datetime import datetime


@dataclass
class FilesPaths:
    id: int
    path: str
    created_at: datetime


@dataclass
class Users:
    id: int
    name: str
