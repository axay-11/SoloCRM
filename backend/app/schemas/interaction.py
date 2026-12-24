from datetime import date, datetime
from typing import ClassVar

from pydantic import BaseModel, Field

from app.models.enums import Channel, ContactStatus, ResponseType
from app.schemas.common import InputModel, PatchModel
from app.schemas.user import UserRef

_FOLLOW_UP_DOC = "If provided, replaces the contact's next follow-up date (null clears it)."
_STATUS_DOC = "If provided, sets the contact's status; otherwise it auto-advances."


class InteractionCreate(InputModel):
    contacted_on: date
    channel: Channel
    message: str | None = Field(None, max_length=5000, description="What you sent or discussed")
    response_type: ResponseType = ResponseType.AWAITING
    response: str | None = Field(None, max_length=5000, description="What they said")
    # Applied to the parent contact, not stored on the interaction.
    next_follow_up: date | None = Field(None, description=_FOLLOW_UP_DOC)
    status: ContactStatus | None = Field(None, description=_STATUS_DOC)


class InteractionUpdate(PatchModel):
    non_nullable: ClassVar[tuple[str, ...]] = ("contacted_on", "channel", "response_type")

    contacted_on: date | None = None
    channel: Channel | None = None
    message: str | None = Field(None, max_length=5000)
    response_type: ResponseType | None = None
    response: str | None = Field(None, max_length=5000)
    next_follow_up: date | None = Field(None, description=_FOLLOW_UP_DOC)
    status: ContactStatus | None = Field(None, description=_STATUS_DOC)


class InteractionOut(BaseModel):
    id: str
    contact_id: str
    contacted_on: date
    channel: Channel
    message: str | None = None
    response_type: ResponseType
    response: str | None = None
    created_by: UserRef | None = None
    created_at: datetime
    updated_at: datetime
