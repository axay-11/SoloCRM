from datetime import date, timedelta

from app.core.exceptions import NotFoundError
from app.models.enums import AuditAction, ContactSort, ContactStatus, FollowUpFilter
from app.repositories.contact_repository import ContactRepository
from app.repositories.interaction_repository import InteractionRepository
from app.schemas.contact import ContactCreate, ContactOut, ContactPage, ContactUpdate
from app.schemas.user import UserOut
from app.services.audit_service import AuditService, diff

UPCOMING_DAYS = 7


def follow_up_criteria(bucket: FollowUpFilter, today: date) -> dict:
    """Translate a follow-up bucket into repository filter arguments."""
    one_day = timedelta(days=1)
    if bucket is FollowUpFilter.OVERDUE:
        return {"follow_up_to": today - one_day}
    if bucket is FollowUpFilter.TODAY:
        return {"follow_up_from": today, "follow_up_to": today}
    if bucket is FollowUpFilter.UPCOMING:
        return {
            "follow_up_from": today + one_day,
            "follow_up_to": today + timedelta(days=UPCOMING_DAYS),
        }
    return {"has_follow_up": bucket is FollowUpFilter.SCHEDULED}


class ContactService:
    def __init__(
        self,
        contacts: ContactRepository,
        interactions: InteractionRepository,
        audit: AuditService,
    ) -> None:
        self._contacts = contacts
        self._interactions = interactions
        self._audit = audit

    async def _log(self, action: AuditAction, actor: UserOut, contact: dict, **extra) -> None:
        await self._audit.record(
            action, actor, entity_type="contact", entity_id=contact["id"],
            label=contact["name"], contact_id=contact["id"], **extra,
        )

    async def create(self, payload: ContactCreate, actor: UserOut) -> ContactOut:
        stamp = {"created_by": actor.ref(), "updated_by": actor.ref()}
        doc = await self._contacts.insert({**payload.model_dump(), **stamp})
        await self._log(AuditAction.CONTACT_CREATED, actor, doc)
        return ContactOut.model_validate(doc)

    async def get(self, contact_id: str) -> ContactOut:
        doc = await self._contacts.get(contact_id)
        if doc is None:
            raise NotFoundError("Contact", contact_id)
        return ContactOut.model_validate(doc)

    async def list(
        self,
        *,
        search: str | None = None,
        status: ContactStatus | None = None,
        follow_up: FollowUpFilter | None = None,
        sort: ContactSort = ContactSort.FOLLOW_UP,
        skip: int = 0,
        limit: int = 50,
        today: date | None = None,
    ) -> ContactPage:
        criteria = follow_up_criteria(follow_up, today or date.today()) if follow_up else {}
        items, total = await self._contacts.find(
            search=search, status=status, sort=sort, skip=skip, limit=limit, **criteria
        )
        return ContactPage(items=items, total=total)

    async def update(
        self, contact_id: str, payload: ContactUpdate, actor: UserOut
    ) -> ContactOut:
        changes = payload.model_dump(exclude_unset=True)
        before = await self._contacts.get(contact_id)
        if before is None:
            raise NotFoundError("Contact", contact_id)
        if not changes:
            return ContactOut.model_validate(before)
        doc = await self._contacts.update(contact_id, {**changes, "updated_by": actor.ref()})
        if doc is None:
            raise NotFoundError("Contact", contact_id)
        changed = diff(before, doc, changes)
        if changed:
            await self._log(AuditAction.CONTACT_UPDATED, actor, doc, changes=changed)
        return ContactOut.model_validate(doc)

    async def delete(self, contact_id: str, actor: UserOut) -> None:
        doc = await self._contacts.get(contact_id)
        if doc is None or not await self._contacts.delete(contact_id):
            raise NotFoundError("Contact", contact_id)
        removed = await self._interactions.delete_by_contact(contact_id)
        note = f"Also deleted {removed} interaction(s)" if removed else None
        await self._log(AuditAction.CONTACT_DELETED, actor, doc, note=note)
