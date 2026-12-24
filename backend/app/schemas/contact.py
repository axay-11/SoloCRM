from datetime import date, datetime
from typing import ClassVar

from pydantic import BaseModel, Field

from app.models.enums import ContactStatus, ResponseType
from app.schemas.common import InputModel, PatchModel
from app.schemas.user import UserRef


class ContactCreate(InputModel):
    name: str = Field(max_length=120, description="Point of contact's name")
    company: str | None = Field(None, max_length=120)
    designation: str | None = Field(None, max_length=120)
    email: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=40)
    linkedin_url: str | None = Field(None, max_length=300)
    source: str | None = Field(None, max_length=80, description="Where the lead came from")
    status: ContactStatus = ContactStatus.NEW
    notes: str | None = Field(None, max_length=5000)
    next_follow_up: date | None = None


class ContactUpdate(PatchModel):
    non_nullable: ClassVar[tuple[str, ...]] = ("name", "status")

    name: str | None = Field(None, max_length=120)
    company: str | None = Field(None, max_length=120)
    designation: str | None = Field(None, max_length=120)
    email: str | None = Field(None, max_length=200)
    phone: str | None = Field(None, max_length=40)
    linkedin_url: str | None = Field(None, max_length=300)
    source: str | None = Field(None, max_length=80)
    status: ContactStatus | None = None
    notes: str | None = Field(None, max_length=5000)
    next_follow_up: date | None = None


class ContactOut(BaseModel):
    id: str
    name: str
    company: str | None = None
    designation: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    source: str | None = None
    status: ContactStatus
    notes: str | None = None
    next_follow_up: date | None = None
    # Denormalised from the interaction log so lists need no joins.
    interaction_count: int = 0
    last_contacted_on: date | None = None
    last_response_type: ResponseType | None = None
    last_response: str | None = None
    created_by: UserRef | None = None
    updated_by: UserRef | None = None
    created_at: datetime
    updated_at: datetime


class ContactPage(BaseModel):
    items: list[ContactOut]
    total: int
