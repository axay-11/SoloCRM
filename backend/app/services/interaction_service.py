from app.core.exceptions import NotFoundError
from app.models.enums import AuditAction, ContactStatus, ResponseType
from app.repositories.contact_repository import ContactRepository
from app.repositories.interaction_repository import InteractionRepository
from app.schemas.interaction import InteractionCreate, InteractionOut, InteractionUpdate
from app.schemas.user import UserOut
from app.services.audit_service import AuditService, diff, initial

# Fields on interaction payloads that are applied to the parent contact instead.
_CONTACT_FIELDS = {"next_follow_up", "status"}
_EARLY_STAGES = (ContactStatus.NEW, ContactStatus.CONTACTED)
# What the audit log shows for a newly logged interaction.
_AUDIT_FIELDS = ("contacted_on", "channel", "response_type")


def advance_status(current: ContactStatus, response_type: ResponseType) -> ContactStatus:
    """Move an early-stage contact forward based on an interaction's outcome.

    Later stages (in talks, proposal sent, won, ...) are only changed explicitly.
    """
    if current in _EARLY_STAGES and response_type is not ResponseType.AWAITING:
        return ContactStatus.REPLIED
    if current is ContactStatus.NEW:
        return ContactStatus.CONTACTED
    return current


class InteractionService:
    def __init__(
        self,
        interactions: InteractionRepository,
        contacts: ContactRepository,
        audit: AuditService,
    ) -> None:
        self._interactions = interactions
        self._contacts = contacts
        self._audit = audit

    async def list_for_contact(self, contact_id: str) -> list[InteractionOut]:
        await self._require_contact(contact_id)
        docs = await self._interactions.list_by_contact(contact_id)
        return [InteractionOut.model_validate(doc) for doc in docs]

    async def create(
        self, contact_id: str, payload: InteractionCreate, actor: UserOut
    ) -> InteractionOut:
        contact = await self._require_contact(contact_id)
        fields = payload.model_dump(exclude=_CONTACT_FIELDS)
        doc = await self._interactions.insert(
            {**fields, "contact_id": contact_id, "created_by": actor.ref()}
        )
        contact_changes = await self._sync_contact(contact, payload, payload.response_type, actor)
        await self._log(
            AuditAction.INTERACTION_CREATED, actor, doc, contact,
            changes=initial(doc, _AUDIT_FIELDS) + contact_changes,
        )
        return InteractionOut.model_validate(doc)

    async def update(
        self, interaction_id: str, payload: InteractionUpdate, actor: UserOut
    ) -> InteractionOut:
        before = await self._interactions.get(interaction_id)
        if before is None:
            raise NotFoundError("Interaction", interaction_id)
        changes = payload.model_dump(exclude_unset=True, exclude=_CONTACT_FIELDS)
        doc = await self._interactions.update(interaction_id, changes) if changes else before
        if doc is None:
            raise NotFoundError("Interaction", interaction_id)

        changed = diff(before, doc, changes)
        contact = await self._contacts.get(doc["contact_id"])
        if contact is not None:
            changed += await self._sync_contact(
                contact, payload, ResponseType(doc["response_type"]), actor
            )
        if changed:
            await self._log(AuditAction.INTERACTION_UPDATED, actor, doc, contact, changes=changed)
        return InteractionOut.model_validate(doc)

    async def delete(self, interaction_id: str, actor: UserOut) -> None:
        doc = await self._interactions.get(interaction_id)
        if doc is None or not await self._interactions.delete(interaction_id):
            raise NotFoundError("Interaction", interaction_id)
        contact = await self._contacts.update(
            doc["contact_id"], await self._summary(doc["contact_id"])
        )
        await self._log(
            AuditAction.INTERACTION_DELETED, actor, doc, contact,
            note=f"Interaction dated {doc['contacted_on']}",
        )

    async def _log(
        self, action: AuditAction, actor: UserOut, doc: dict, contact: dict | None, **extra
    ) -> None:
        await self._audit.record(
            action, actor, entity_type="interaction", entity_id=doc["id"],
            label=contact["name"] if contact else None, contact_id=doc["contact_id"], **extra,
        )

    async def _require_contact(self, contact_id: str) -> dict:
        contact = await self._contacts.get(contact_id)
        if contact is None:
            raise NotFoundError("Contact", contact_id)
        return contact

    async def _summary(self, contact_id: str) -> dict:
        """Recompute the contact fields that are derived from its interaction log."""
        latest = await self._interactions.latest_for_contact(contact_id) or {}
        return {
            "interaction_count": await self._interactions.count_by_contact(contact_id),
            "last_contacted_on": latest.get("contacted_on"),
            "last_response_type": latest.get("response_type"),
            "last_response": latest.get("response"),
        }

    async def _sync_contact(
        self,
        contact: dict,
        payload: InteractionCreate | InteractionUpdate,
        response_type: ResponseType,
        actor: UserOut,
    ) -> list[dict]:
        """Update the parent contact; returns its status / follow-up changes for the audit log."""
        changes = await self._summary(contact["id"])
        changes["updated_by"] = actor.ref()
        changes["status"] = payload.status or advance_status(
            ContactStatus(contact["status"]), response_type
        )
        if "next_follow_up" in payload.model_fields_set:
            changes["next_follow_up"] = payload.next_follow_up
        updated = await self._contacts.update(contact["id"], changes)
        return diff(contact, updated or contact, _CONTACT_FIELDS)
