import secrets
from typing import Optional
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.config import settings
from app.models.schemas import RepoInfo

SESSION_USER_FIELDS = ("login", "name", "avatar_url", "html_url", "public_repos", "followers", "following")

router = APIRouter(prefix="/auth/github", tags=["auth"])

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_API_BASE = "https://api.github.com"


def _require_oauth_config() -> None:
    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(
            status_code=500,
            detail="GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET must be set in backend/.env",
        )


@router.get("")
async def github_login(request: Request) -> RedirectResponse:
    _require_oauth_config()
    state = secrets.token_urlsafe(24)
    request.session["oauth_state"] = state
    params = {
        "client_id": settings.github_client_id,
        "redirect_uri": settings.github_redirect_uri,
        "scope": "read:user repo",
        "state": state,
    }
    return RedirectResponse(f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}")


@router.get("/callback")
async def github_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    error_description: Optional[str] = None,
) -> RedirectResponse:
    _require_oauth_config()

    if error:
        raise HTTPException(status_code=400, detail=error_description or error)
    if not code:
        raise HTTPException(status_code=400, detail="GitHub did not send an authorization code.")

    expected_state = request.session.pop("oauth_state", None)
    if not expected_state or state != expected_state:
        raise HTTPException(status_code=400, detail="Invalid OAuth state. Please try signing in again.")

    async with httpx.AsyncClient(timeout=10.0) as client:
        token_response = await client.post(
            GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
        )
        if token_response.status_code >= 400:
            raise HTTPException(status_code=502, detail="Failed to reach GitHub's token endpoint.")

        token_data = token_response.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=400,
                detail=token_data.get("error_description", "GitHub did not return an access token."),
            )

        user_response = await client.get(
            GITHUB_USER_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if user_response.status_code >= 400:
            raise HTTPException(status_code=502, detail="Failed to fetch GitHub user profile.")

    user_data = user_response.json()
    request.session["user"] = {field: user_data.get(field) for field in SESSION_USER_FIELDS}
    request.session["access_token"] = access_token

    return RedirectResponse(url=settings.frontend_url)


@router.get("/me")
async def github_me(request: Request) -> dict:
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in.")
    return user


@router.post("/logout")
async def github_logout(request: Request) -> dict[str, bool]:
    request.session.pop("user", None)
    request.session.pop("access_token", None)
    return {"logged_out": True}


@router.get("/repos")
async def github_my_repos(request: Request) -> list[RepoInfo]:
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in.")

    access_token = request.session.get("access_token")

    async with httpx.AsyncClient(base_url=GITHUB_API_BASE, timeout=15.0) as client:
        if access_token:
            # Authenticated: returns every repo the user owns, public and private.
            response = await client.get(
                "/user/repos",
                params={"sort": "updated", "per_page": 100, "affiliation": "owner", "visibility": "all"},
                headers={
                    "Accept": "application/vnd.github+json",
                    "Authorization": f"Bearer {access_token}",
                },
            )
        else:
            # Older session predating the "repo" scope — fall back to public repos only.
            response = await client.get(
                f"/users/{user['login']}/repos",
                params={"sort": "updated", "per_page": 100},
                headers={"Accept": "application/vnd.github+json"},
            )
        if response.status_code >= 400:
            raise HTTPException(status_code=502, detail="Failed to fetch repositories from GitHub.")

    return [RepoInfo.model_validate(repo) for repo in response.json()]
