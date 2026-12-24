import asyncio
from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.core.exceptions import AppError, UnauthorizedError
from app.core.security import hash_password, hash_token, new_session_token, verify_password
from app.models.enums import AuditAction
from app.repositories.session_repository import SessionRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import PasswordChange, UserOut
from app.services.audit_service import AuditService

# Verified when the username is unknown, so both failure cases take the same time.
_DUMMY_HASH = hash_password("not-a-real-password")


class AuthService:
    def __init__(
        self, users: UserRepository, sessions: SessionRepository, audit: AuditService
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._audit = audit

    async def _log(self, action: AuditAction, user: UserOut, **extra) -> None:
        await self._audit.record(
            action, user, entity_type="user", entity_id=user.id, label=user.username, **extra
        )

    async def _log_failed_login(self, username: str, doc: dict | None, reason: str) -> None:
        await self._audit.record(
            AuditAction.LOGIN_FAILED, None, entity_type="user",
            entity_id=doc["id"] if doc else None, label=username, note=reason,
        )

    async def login(self, username: str, password: str) -> tuple[UserOut, str]:
        """Check the credentials and start a session. Returns the user and the session token."""
        username = username.strip().lower()
        doc = await self._users.get_by_username(username)
        stored = doc["password_hash"] if doc else _DUMMY_HASH
        valid = await asyncio.to_thread(verify_password, password, stored)
        if doc is None or not valid:
            reason = "Wrong password" if doc else "Unknown username"
            await self._log_failed_login(username, doc, reason)
            raise UnauthorizedError("Incorrect username or password")
        if not doc["is_active"]:
            await self._log_failed_login(username, doc, "Account is deactivated")
            raise UnauthorizedError("This account has been deactivated")

        token = new_session_token()
        expires_at = datetime.now(timezone.utc) + timedelta(days=get_settings().session_days)
        await self._sessions.create(hash_token(token), doc["id"], expires_at)
        user = UserOut.model_validate(doc)
        await self._log(AuditAction.LOGIN, user)
        return user, token

    async def logout(self, token: str | None) -> None:
        if not token:
            return
        session = await self._sessions.get_by_token_hash(hash_token(token))
        if session is None:
            return
        await self._sessions.delete_by_token_hash(hash_token(token))
        doc = await self._users.get(session["user_id"])
        if doc is not None:
            await self._log(AuditAction.LOGOUT, UserOut.model_validate(doc))

    async def authenticate(self, token: str | None) -> UserOut:
        """Resolve a session token to its (still active) user."""
        if not token:
            raise UnauthorizedError("Please log in")
        session = await self._sessions.get_by_token_hash(hash_token(token))
        if session is None or session["expires_at"] <= datetime.now(timezone.utc):
            raise UnauthorizedError("Your session has expired. Please log in again")
        doc = await self._users.get(session["user_id"])
        if doc is None or not doc["is_active"]:
            raise UnauthorizedError("Please log in")
        return UserOut.model_validate(doc)

    async def change_password(self, user: UserOut, payload: PasswordChange, token: str) -> None:
        doc = await self._users.get(user.id)
        valid = await asyncio.to_thread(
            verify_password, payload.current_password, doc["password_hash"]
        )
        if not valid:
            raise AppError("Current password is incorrect")
        new_hash = await asyncio.to_thread(hash_password, payload.new_password)
        await self._users.update(user.id, {"password_hash": new_hash})
        # Sign out every other device; the session making this request stays valid.
        await self._sessions.delete_by_user(user.id, keep_token_hash=hash_token(token))
        await self._log(AuditAction.PASSWORD_CHANGED, user)
