from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.api.v1 import audit, auth, contacts, dashboard, interactions, users

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)

# Everything below needs a logged-in user; admin-only routes add their own check.
_login_required = [Depends(get_current_user)]
api_router.include_router(users.router, dependencies=_login_required)
api_router.include_router(audit.router, dependencies=_login_required)
api_router.include_router(contacts.router, dependencies=_login_required)
api_router.include_router(interactions.router, dependencies=_login_required)
api_router.include_router(dashboard.router, dependencies=_login_required)
