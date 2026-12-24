from collections.abc import Iterable
from datetime import date, datetime, time, timedelta

from app.models.enums import AuditAction, AuditCategory
from app.repositories.audit_repository import AuditRepository
from app.schemas.audit import AuditLogPage
from app.schemas.user import UserOut


def diff(before: dict, after: dict, fields: Iterable[str]) -> list[dict]:
    """The fields whose stored value differs between two versions of a document."""
    return [
        {"field": field, "old": before.get(field), "new": after.get(field)}
        for field in fields
        if before.get(field) != after.get(field)
    ]


def initial(doc: dict, fields: Iterable[str]) -> list[dict]:
    """The starting values of a new document, in the same shape as `diff`."""
    return [{"field": f, "old": None, "new": doc[f]} for f in fields if doc.get(f) is not None]


class AuditService:
    """Records who did what, and when. Passwords and other secrets are never stored here."""

    def __init__(self, logs: AuditRepository) -> None:
        self._logs = logs

    async def record(
        self,
        action: AuditAction,
        actor: UserOut | None,
        *,
        entity_type: str,
        entity_id: str | None = None,
        label: str | None = None,
        contact_id: str | None = None,
        changes: list[dict] | None = None,
        note: str | None = None,
    ) -> None:
        await self._logs.insert({
            "action": action,
            "actor": actor.ref() if actor else None,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "entity_label": label,
            "contact_id": contact_id,
            "changes": changes or [],
            "note": note,
        })

    async def list(
        self,
        *,
        actor_id: str | None = None,
        category: AuditCategory | None = None,
        contact_id: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        tz_offset_minutes: int = 0,
        skip: int = 0,
        limit: int = 50,
    ) -> AuditLogPage:
        # Day boundaries are the client's local midnights (offset as JS getTimezoneOffset()).
        shift = timedelta(minutes=tz_offset_minutes)
        since = datetime.combine(date_from, time.min) + shift if date_from else None
        until = datetime.combine(date_to, time.min) + timedelta(days=1) + shift if date_to else None
        items, total = await self._logs.find(
            actor_id=actor_id, category=category, contact_id=contact_id,
            since=since, until=until, skip=skip, limit=limit,
        )
        return AuditLogPage(items=items, total=total)
