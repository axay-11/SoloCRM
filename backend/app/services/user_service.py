import asyncio

from pymongo.errors import DuplicateKeyError

from app.core.config import get_settings
from app.core.exceptions import AppError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.models.enums import AuditAction, Role
from app.repositories.session_repository import SessionRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.services.audit_service import AuditService, diff, initial


class UserService:
    def __init__(
        self, users: UserRepository, sessions: SessionRepository, audit: AuditService
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._audit = audit

    async def _log(self, action: AuditAction, actor: UserOut | None, user: dict, **extra) -> None:
        await self._audit.record(
            action, actor, entity_type="user", entity_id=user["id"], label=user["username"], **extra
        )

    async def ensure_super_admin(self) -> None:
        """Create the super admin from settings on first start. Never overwrites an existing one."""
        settings = get_settings()
        username = settings.admin_username.strip().lower()
        if await self._users.get_by_username(username):
            return
        try:
            doc = await self._users.insert({
                "username": username,
                "name": settings.admin_name,
                "password_hash": hash_password(settings.admin_password),
                "role": Role.ADMIN,
                "is_active": True,
                "is_super_admin": True,
            })
        except DuplicateKeyError:  # another process created it first
            return
        await self._log(
            AuditAction.USER_CREATED, None, doc,
            changes=initial(doc, ["role"]), note="Super admin created on first start",
        )

    async def list(self) -> list[UserOut]:
        return [UserOut.model_validate(doc) for doc in await self._users.list_all()]

    async def create(self, payload: UserCreate, actor: UserOut) -> UserOut:
        fields = payload.model_dump(exclude={"password"})
        fields["password_hash"] = await asyncio.to_thread(hash_password, payload.password)
        fields.update(is_active=True, is_super_admin=False, created_by=actor.ref())
        try:
            doc = await self._users.insert(fields)
        except DuplicateKeyError:
            raise ConflictError(f"Username '{payload.username}' is already taken") from None
        await self._log(AuditAction.USER_CREATED, actor, doc, changes=initial(doc, ["name", "role"]))
        return UserOut.model_validate(doc)

    async def update(self, user_id: str, payload: UserUpdate, actor: UserOut) -> UserOut:
        doc = await self._users.get(user_id)
        if doc is None:
            raise NotFoundError("User", user_id)
        target = UserOut.model_validate(doc)
        changes = payload.model_dump(exclude_none=True)

        is_self = target.id == actor.id
        if target.is_super_admin and not is_self:
            raise ForbiddenError("Only the super admin can change the super admin account")
        role_changed = "role" in changes and changes["role"] != target.role
        deactivated = changes.get("is_active") is False and target.is_active
        if is_self and (role_changed or deactivated):
            raise AppError("You cannot change your own role or deactivate your own account")

        password = changes.pop("password", None)
        if password:
            changes["password_hash"] = await asyncio.to_thread(hash_password, password)
        if not changes:
            return target

        before = doc
        doc = await self._users.update(user_id, changes)
        if deactivated or (password and not is_self):
            await self._sessions.delete_by_user(user_id)  # sign the user out everywhere

        changed = diff(before, doc, ("name", "role", "is_active"))
        if changed or password:
            note = "Password reset" if password else None
            await self._log(AuditAction.USER_UPDATED, actor, doc, changes=changed, note=note)
        return UserOut.model_validate(doc)
