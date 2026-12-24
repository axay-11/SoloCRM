from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.models.enums import Role

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=3, max_length=40,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]*$",
    ),
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
# Passwords are taken exactly as typed (no trimming).
Password = Annotated[str, Field(min_length=8, max_length=200)]


class UserRef(BaseModel):
    """Who did something, copied onto the record so it survives later changes to the user."""

    id: str
    username: str
    name: str


class UserOut(BaseModel):
    id: str
    username: str
    name: str
    role: Role
    is_active: bool
    is_super_admin: bool = False
    created_by: UserRef | None = None
    created_at: datetime

    def ref(self) -> dict[str, str]:
        return {"id": self.id, "username": self.username, "name": self.name}


class UserCreate(BaseModel):
    username: Username
    name: Name
    password: Password
    role: Role = Role.USER


class UserUpdate(BaseModel):
    """Every field is optional; omitted (or null) fields are left unchanged."""

    name: Name | None = None
    role: Role | None = None
    is_active: bool | None = None
    password: Password | None = Field(None, description="Sets a new password for the user")


class LoginRequest(BaseModel):
    username: str = Field(max_length=40)
    password: str = Field(max_length=200)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: Password
