import asyncio
from datetime import date

from app.models.enums import ContactSort, FollowUpFilter
from app.repositories.contact_repository import ContactRepository
from app.schemas.dashboard import DashboardOut, FollowUpBucket
from app.services.contact_service import follow_up_criteria

_BUCKET_LIMIT = 100


class DashboardService:
    def __init__(self, contacts: ContactRepository) -> None:
        self._contacts = contacts

    async def _bucket(self, bucket: FollowUpFilter, today: date) -> FollowUpBucket:
        items, total = await self._contacts.find(
            sort=ContactSort.FOLLOW_UP, limit=_BUCKET_LIMIT, **follow_up_criteria(bucket, today)
        )
        return FollowUpBucket(items=items, total=total)

    async def get(self, today: date | None = None) -> DashboardOut:
        today = today or date.today()
        by_status, overdue, due_today, upcoming = await asyncio.gather(
            self._contacts.count_by_status(),
            self._bucket(FollowUpFilter.OVERDUE, today),
            self._bucket(FollowUpFilter.TODAY, today),
            self._bucket(FollowUpFilter.UPCOMING, today),
        )
        return DashboardOut(
            today=today,
            total_contacts=sum(by_status.values()),
            by_status=by_status,
            overdue=overdue,
            due_today=due_today,
            upcoming=upcoming,
        )
