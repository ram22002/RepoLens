from urllib.parse import urlencode
import httpx
from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User, UserPreference
from app.schemas import AuthStatusResponse, UserPublic
from app.security import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    create_oauth_state,
    create_session_token,
    decrypt_token,
    encrypt_token,
    verify_oauth_state,
    verify_session_token,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _to_user_public(user: User) -> UserPublic:
    return UserPublic(
        id=user.id,
        github_id=user.github_id,
        login=user.login,
        name=user.name,
        email=user.email,
        avatar_url=user.avatar_url,
    )


def get_optional_user(
    session_cookie: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User | None:
    if not session_cookie:
        return None
    user_id = verify_session_token(session_cookie)
    if user_id is None:
        return None
    return db.get(User, user_id)


def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in with GitHub.",
        )
    return user


def get_user_github_token(user: User | None) -> str | None:
    if user is None:
        return None
    try:
        return decrypt_token(user.encrypted_access_token)
    except ValueError:
        return None


@router.get("/me", response_model=AuthStatusResponse)
def auth_me(user: User | None = Depends(get_optional_user)) -> AuthStatusResponse:
    settings = get_settings()
    oauth_configured = bool(settings.github_client_id and settings.github_client_secret)
    return AuthStatusResponse(
        authenticated=user is not None,
        oauth_configured=oauth_configured,
        user=_to_user_public(user) if user else None,
    )


@router.get("/github/login")
def github_login() -> RedirectResponse:
    settings = get_settings()
    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth is not configured on the server. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET.",
        )

    state = create_oauth_state()
    params = urlencode(
        {
            "client_id": settings.github_client_id,
            "redirect_uri": settings.github_redirect_uri,
            "scope": "read:user user:email public_repo",
            "state": state,
        }
    )
    return RedirectResponse(url=f"https://github.com/login/oauth/authorize?{params}", status_code=302)


@router.get("/github/callback")
async def github_callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    if error:
        return RedirectResponse(url=f"{settings.frontend_url}/?auth_error={error}", status_code=302)

    if not code or not state or not verify_oauth_state(state):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state.",
        )

    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GitHub OAuth is not configured.",
        )

    async with httpx.AsyncClient(timeout=15.0) as client:
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
        )
        if token_resp.status_code >= 400:
            raise HTTPException(status_code=502, detail="Failed to exchange GitHub OAuth code")
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            err_desc = token_data.get("error_description") or token_data.get("error") or "oauth_failed"
            return RedirectResponse(url=f"{settings.frontend_url}/?auth_error={err_desc}", status_code=302)

        user_resp = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "RepoLens/1.0",
            },
        )
        if user_resp.status_code >= 400:
            raise HTTPException(status_code=502, detail="Failed to fetch GitHub user profile")
        gh_user = user_resp.json()

    github_id = int(gh_user["id"])
    encrypted = encrypt_token(access_token)
    user = db.scalar(select(User).where(User.github_id == github_id))
    if user is None:
        user = User(
            github_id=github_id,
            login=gh_user["login"],
            name=gh_user.get("name"),
            email=gh_user.get("email"),
            avatar_url=gh_user.get("avatar_url"),
            encrypted_access_token=encrypted,
        )
        db.add(user)
        db.flush()
        db.add(UserPreference(user_id=user.id))
    else:
        user.login = gh_user["login"]
        user.name = gh_user.get("name")
        user.email = gh_user.get("email")
        user.avatar_url = gh_user.get("avatar_url")
        user.encrypted_access_token = encrypted

    db.commit()
    db.refresh(user)

    session_token = create_session_token(user.id)
    response = RedirectResponse(url=settings.frontend_url, status_code=302)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        samesite="lax",
        secure=settings.environment == "production",
        path="/",
    )
    return response


@router.post("/logout")
def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"ok": True}
