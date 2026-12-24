from fastapi import APIRouter, Response, status

from app.api.deps import SESSION_COOKIE, AuthServiceDep, CurrentUser, SessionToken
from app.core.config import get_settings
from app.schemas.user import LoginRequest, PasswordChange, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=UserOut)
async def login(payload: LoginRequest, response: Response, auth: AuthServiceDep):
    user, token = await auth.login(payload.username, payload.password)
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 86_400,
        httponly=True,  # not readable from JavaScript
        samesite="strict",  # never sent on cross-site requests
        secure=settings.cookie_secure,
        path=settings.cookie_path,
    )
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, auth: AuthServiceDep, token: SessionToken = None):
    await auth.logout(token)
    response.delete_cookie(SESSION_COOKIE, path=get_settings().cookie_path)


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: PasswordChange, user: CurrentUser, auth: AuthServiceDep, token: SessionToken = None
):
    await auth.change_password(user, payload, token)
