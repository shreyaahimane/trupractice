import secrets
from typing import Optional
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.config import settings
from app.models.schemas import (
    CommitDetail,
    GithubUserInfo,
    PullRequestSummary,
    RepoActivity,
    RepoCommitsResponse,
    RepoInfo,
    TokenLoginRequest,
    UserActivityResponse,
)
from app.services.github_service import (
    GithubServiceError,
    fetch_all_accessible_repos,
    fetch_repo_commits_for_user,
    fetch_user_activity,
)
from app.services.llm_service import LlmServiceError, analyze_commits, analyze_user_activity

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


def _compute_scope_warning(raw_scopes: Optional[str]) -> Optional[str]:
    """Warn when a token's scopes won't allow reading private repos.

    Only classic tokens report scopes (via the token response's `scope` field, or
    the `X-OAuth-Scopes` response header). Fine-grained PATs report neither, so
    `raw_scopes` will be None and we can't verify — in that case, stay silent
    rather than risk a false warning.
    """
    if raw_scopes is None:
        return None
    scopes = {s.strip() for s in raw_scopes.split(",") if s.strip()}
    if "repo" not in scopes:
        return (
            "This token doesn't have the 'repo' scope, so private repositories, their "
            "commits, and pull requests won't be visible. Create a new token with the "
            "'repo' and 'read:user' scopes for full access."
        )
    return None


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
            headers={"Authorization": f"token {access_token}"},
        )
        if user_response.status_code >= 400:
            raise HTTPException(status_code=502, detail="Failed to fetch GitHub user profile.")

    user_data = user_response.json()
    session_user = {field: user_data.get(field) for field in SESSION_USER_FIELDS}
    session_user["scope_warning"] = _compute_scope_warning(token_data.get("scope"))
    request.session["user"] = session_user
    request.session["access_token"] = access_token

    return RedirectResponse(url=settings.frontend_url)


@router.post("/token")
async def github_token_login(request: Request, payload: TokenLoginRequest) -> dict:
    token = payload.token.strip()
    if not token:
        raise HTTPException(status_code=400, detail="A GitHub personal access token is required.")

    async with httpx.AsyncClient(timeout=10.0) as client:
        user_response = await client.get(
            GITHUB_USER_URL,
            headers={"Authorization": f"token {token}", "Accept": "application/vnd.github+json"},
        )

    if user_response.status_code == 401:
        raise HTTPException(status_code=401, detail="That GitHub token is invalid or has expired.")
    if user_response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Failed to verify the GitHub token.")

    user_data = user_response.json()
    session_user = {field: user_data.get(field) for field in SESSION_USER_FIELDS}
    session_user["scope_warning"] = _compute_scope_warning(user_response.headers.get("X-OAuth-Scopes"))
    request.session["user"] = session_user
    request.session["access_token"] = token

    return session_user


@router.get("/me")
async def github_me(request: Request) -> dict:
    user = request.session.get("user")
    access_token = request.session.get("access_token")
    if not user or not access_token:
        # A user without a token is unusable — every other endpoint needs the
        # token, so don't report this half-populated session as "logged in".
        # Clear it so the frontend cleanly falls back to the login screen
        # instead of looping on activity/repos calls that will keep failing.
        request.session.pop("user", None)
        request.session.pop("access_token", None)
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

    if access_token:
        # Authenticated: every repo owned by, or accessible to (as a collaborator
        # or org member), this token — public and private, fully paginated.
        try:
            repos = await fetch_all_accessible_repos(access_token)
        except GithubServiceError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    else:
        # Older session predating the "repo" scope — fall back to public repos only.
        async with httpx.AsyncClient(base_url=GITHUB_API_BASE, timeout=15.0) as client:
            response = await client.get(
                f"/users/{user['login']}/repos",
                params={"sort": "updated", "per_page": 100},
                headers={"Accept": "application/vnd.github+json"},
            )
            if response.status_code >= 400:
                raise HTTPException(status_code=502, detail="Failed to fetch repositories from GitHub.")
        repos = response.json()

    return [RepoInfo.model_validate(repo) for repo in repos]


@router.get("/activity")
async def github_my_activity(request: Request, github_token: Optional[str] = None) -> UserActivityResponse:
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in.")

    # Prefer a token the user pasted manually (e.g. a PAT with broader scopes or a
    # higher rate limit) over the OAuth session token, same fallback order used by /api/analyze.
    access_token = github_token or request.session.get("access_token")
    if not access_token:
        raise HTTPException(status_code=401, detail="No GitHub access token available.")

    try:
        repos = await fetch_all_accessible_repos(access_token)
    except GithubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    try:
        activity = await fetch_user_activity(access_token, user["login"], repos)
    except GithubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    try:
        analysis, token_usage = await analyze_user_activity(user, activity)
    except LlmServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return UserActivityResponse(
        user=GithubUserInfo.model_validate(user),
        repos_analyzed=[RepoActivity.model_validate(repo) for repo in activity["repos_activity"]],
        repos_owned=activity["repos_owned"],
        total_commits=activity["total_commits"],
        pull_requests=PullRequestSummary.model_validate(activity["pull_requests"]),
        analysis=analysis,
        token_usage=token_usage,
    )


@router.get("/repo-commits")
async def github_repo_commits(request: Request, repo: str) -> RepoCommitsResponse:
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in.")

    access_token = request.session.get("access_token")
    if not access_token:
        raise HTTPException(status_code=401, detail="No GitHub access token available.")

    owner, _, name = repo.partition("/")
    if not owner or not name:
        raise HTTPException(status_code=400, detail="repo must be in 'owner/name' format.")

    try:
        repo_info, commits, truncated = await fetch_repo_commits_for_user(access_token, owner, name, user["login"])
    except GithubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    try:
        analyses, token_usage = await analyze_commits(repo_info.get("full_name", repo), commits)
    except LlmServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    for commit in commits:
        commit["ai_analysis"] = analyses.get(commit["sha"], "")

    return RepoCommitsResponse(
        repo_name=repo_info.get("name", name),
        repo_full_name=repo_info.get("full_name", repo),
        repo_html_url=repo_info.get("html_url"),
        language=repo_info.get("language"),
        total_commits=len(commits),
        truncated=truncated,
        commits=[CommitDetail.model_validate(c) for c in commits],
        token_usage=token_usage,
    )
