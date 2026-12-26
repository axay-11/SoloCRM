import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pymongo import AsyncMongoClient

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.repositories.audit_repository import AuditRepository
from app.repositories.contact_repository import ContactRepository
from app.repositories.interaction_repository import InteractionRepository
from app.repositories.reminder_repository import ReminderRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.user_repository import UserRepository
from app.services.audit_service import AuditService
from app.services.reminder_service import ReminderService
from app.services.user_service import UserService

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    db = client[settings.mongodb_db]
    await ContactRepository(db).ensure_indexes()
    await InteractionRepository(db).ensure_indexes()
    users, sessions, audit = UserRepository(db), SessionRepository(db), AuditRepository(db)
    await users.ensure_indexes()
    await sessions.ensure_indexes()
    await audit.ensure_indexes()
    await UserService(users, sessions, AuditService(audit)).ensure_super_admin()
    app.state.db = db

    reminder_task = None
    if settings.reminder_emails_enabled:
        reminders = ReminderRepository(db)
        await reminders.ensure_indexes()
        service = ReminderService(ContactRepository(db), reminders, settings)
        reminder_task = asyncio.create_task(service.run_forever())
    yield
    if reminder_task:
        reminder_task.cancel()
        with suppress(asyncio.CancelledError):
            await reminder_task
    await client.close()


def create_app() -> FastAPI:
    app = FastAPI(title=get_settings().app_name, lifespan=lifespan)

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.get("/health", tags=["health"])
    async def health(request: Request) -> dict[str, str]:
        await request.app.state.db.command("ping")
        return {"status": "ok"}

    app.include_router(api_router)

    # Serve the built frontend (if present) so the whole app runs as one process.
    if FRONTEND_DIST.is_dir():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")

    return app


app = create_app()
