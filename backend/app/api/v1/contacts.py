from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import AdminUser, ContactServiceDep, CurrentUser, InteractionServiceDep
from app.models.enums import ContactSort, ContactStatus, FollowUpFilter
from app.schemas.contact import ContactCreate, ContactOut, ContactPage, ContactUpdate
from app.schemas.interaction import InteractionCreate, InteractionOut

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("", response_model=ContactPage)
async def list_contacts(
    service: ContactServiceDep,
    search: Annotated[str | None, Query(max_length=100)] = None,
    status: ContactStatus | None = None,
    follow_up: FollowUpFilter | None = None,
    sort: ContactSort = ContactSort.FOLLOW_UP,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    today: Annotated[date | None, Query(description="Client's local date")] = None,
):
    return await service.list(
        search=search, status=status, follow_up=follow_up,
        sort=sort, skip=skip, limit=limit, today=today,
    )


@router.post("", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
async def create_contact(payload: ContactCreate, admin: AdminUser, service: ContactServiceDep):
    return await service.create(payload, admin)


@router.get("/{contact_id}", response_model=ContactOut)
async def get_contact(contact_id: str, service: ContactServiceDep):
    return await service.get(contact_id)


@router.patch("/{contact_id}", response_model=ContactOut)
async def update_contact(
    contact_id: str, payload: ContactUpdate, user: CurrentUser, service: ContactServiceDep
):
    return await service.update(contact_id, payload, user)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(contact_id: str, admin: AdminUser, service: ContactServiceDep):
    await service.delete(contact_id, admin)


@router.get("/{contact_id}/interactions", response_model=list[InteractionOut])
async def list_interactions(contact_id: str, service: InteractionServiceDep):
    return await service.list_for_contact(contact_id)


@router.post(
    "/{contact_id}/interactions",
    response_model=InteractionOut,
    status_code=status.HTTP_201_CREATED,
)
async def log_interaction(
    contact_id: str, payload: InteractionCreate, user: CurrentUser, service: InteractionServiceDep
):
    return await service.create(contact_id, payload, user)
