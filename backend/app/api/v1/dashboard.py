from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import DashboardServiceDep
from app.schemas.dashboard import DashboardOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
async def get_dashboard(
    service: DashboardServiceDep,
    today: Annotated[date | None, Query(description="Client's local date")] = None,
):
    return await service.get(today)
