from datetime import date

from pydantic import BaseModel

from app.models.enums import ContactStatus
from app.schemas.contact import ContactOut


class FollowUpBucket(BaseModel):
    total: int
    items: list[ContactOut]


class DashboardOut(BaseModel):
    today: date
    total_contacts: int
    by_status: dict[ContactStatus, int]
    overdue: FollowUpBucket
    due_today: FollowUpBucket
    upcoming: FollowUpBucket
