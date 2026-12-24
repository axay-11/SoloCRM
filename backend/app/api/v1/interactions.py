from fastapi import APIRouter, status

from app.api.deps import AdminUser, CurrentUser, InteractionServiceDep
from app.schemas.interaction import InteractionOut, InteractionUpdate

router = APIRouter(prefix="/interactions", tags=["interactions"])


@router.patch("/{interaction_id}", response_model=InteractionOut)
async def update_interaction(
    interaction_id: str,
    payload: InteractionUpdate,
    user: CurrentUser,
    service: InteractionServiceDep,
):
    return await service.update(interaction_id, payload, user)


@router.delete("/{interaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interaction(
    interaction_id: str, admin: AdminUser, service: InteractionServiceDep
):
    await service.delete(interaction_id, admin)
