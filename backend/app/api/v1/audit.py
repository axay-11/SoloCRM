from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, AuditServiceDep
from app.models.enums import AuditCategory
from app.schemas.audit import AuditLogPage

# Read-only and admin-only: there is deliberately no way to edit or delete entries.
router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get("", response_model=AuditLogPage)
async def list_audit_logs(
    _: AdminUser,
    service: AuditServiceDep,
    actor_id: Annotated[str | None, Query(max_length=40, description="Who did it")] = None,
    category: AuditCategory | None = None,
    contact_id: Annotated[str | None, Query(max_length=40)] = None,
    date_from: date | None = None,
    date_to: date | None = None,
    tz_offset: Annotated[
        int, Query(ge=-900, le=900, description="Client's minutes behind UTC")
    ] = 0,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    return await service.list(
        actor_id=actor_id, category=category, contact_id=contact_id,
        date_from=date_from, date_to=date_to, tz_offset_minutes=tz_offset,
        skip=skip, limit=limit,
    )
