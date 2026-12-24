from fastapi import APIRouter, status

from app.api.deps import AdminUser, UserServiceDep
from app.schemas.user import UserCreate, UserOut, UserUpdate

# Every route here is admin-only.
router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(_: AdminUser, service: UserServiceDep):
    return await service.list()


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(payload: UserCreate, admin: AdminUser, service: UserServiceDep):
    return await service.create(payload, admin)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: str, payload: UserUpdate, admin: AdminUser, service: UserServiceDep):
    return await service.update(user_id, payload, admin)
