from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.models.enums import AuditAction
from app.schemas.user import UserRef


class Change(BaseModel):
    field: str
    old: Any = None
    new: Any = None


class AuditLogOut(BaseModel):
    id: str
    created_at: datetime  # when
    actor: UserRef | None = None  # who (null for failed logins and system actions)
    action: AuditAction  # what
    entity_type: str
    entity_id: str | None = None
    entity_label: str | None = None  # e.g. the contact's name at the time
    contact_id: str | None = None
    changes: list[Change] = []
    note: str | None = None


class AuditLogPage(BaseModel):
    items: list[AuditLogOut]
    total: int
