"""Dependency wiring: database -> repositories -> services, plus authentication."""

from typing import Annotated

from fastapi import Cookie, Depends, Request
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenError
from app.models.enums import Role
from app.repositories.audit_repository import AuditRepository
from app.repositories.contact_repository import ContactRepository
from app.repositories.interaction_repository import InteractionRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserOut
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.contact_service import ContactService
from app.services.dashboard_service import DashboardService
from app.services.interaction_service import InteractionService
from app.services.user_service import UserService

SESSION_COOKIE = "solocrm_session"


def get_db(request: Request) -> AsyncDatabase:
    return request.app.state.db


Db = Annotated[AsyncDatabase, Depends(get_db)]


def get_contact_repository(db: Db) -> ContactRepository:
    return ContactRepository(db)


def get_interaction_repository(db: Db) -> InteractionRepository:
    return InteractionRepository(db)


def get_audit_service(db: Db) -> AuditService:
    return AuditService(AuditRepository(db))


Contacts = Annotated[ContactRepository, Depends(get_contact_repository)]
Interactions = Annotated[InteractionRepository, Depends(get_interaction_repository)]
AuditServiceDep = Annotated[AuditService, Depends(get_audit_service)]


def get_contact_service(
    contacts: Contacts, interactions: Interactions, audit: AuditServiceDep
) -> ContactService:
    return ContactService(contacts, interactions, audit)


def get_interaction_service(
    contacts: Contacts, interactions: Interactions, audit: AuditServiceDep
) -> InteractionService:
    return InteractionService(interactions, contacts, audit)


def get_dashboard_service(contacts: Contacts) -> DashboardService:
    return DashboardService(contacts)


ContactServiceDep = Annotated[ContactService, Depends(get_contact_service)]
InteractionServiceDep = Annotated[InteractionService, Depends(get_interaction_service)]
DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]


# --- Users and authentication ---


def get_user_repository(db: Db) -> UserRepository:
    return UserRepository(db)


def get_session_repository(db: Db) -> SessionRepository:
    return SessionRepository(db)


Users = Annotated[UserRepository, Depends(get_user_repository)]
Sessions = Annotated[SessionRepository, Depends(get_session_repository)]


def get_auth_service(users: Users, sessions: Sessions, audit: AuditServiceDep) -> AuthService:
    return AuthService(users, sessions, audit)


def get_user_service(users: Users, sessions: Sessions, audit: AuditServiceDep) -> UserService:
    return UserService(users, sessions, audit)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE, include_in_schema=False)]


async def get_current_user(auth: AuthServiceDep, token: SessionToken = None) -> UserOut:
    """The logged-in user; responds 401 when there is no valid session."""
    return await auth.authenticate(token)


CurrentUser = Annotated[UserOut, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> UserOut:
    if user.role is not Role.ADMIN:
        raise ForbiddenError("Only admins can do this")
    return user


AdminUser = Annotated[UserOut, Depends(require_admin)]
