from fastapi import APIRouter, HTTPException, Request

from app.models.schemas import AnalyzeRequest, AnalyzeResponse, GithubUserInfo, RepoInfo
from app.services.github_service import GithubServiceError, fetch_repo_data
from app.services.llm_service import LlmServiceError, analyze_repository
from app.utils.url_parser import parse_github_repo_url

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: Request, payload: AnalyzeRequest) -> AnalyzeResponse:
    try:
        owner, repo = parse_github_repo_url(payload.repo_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Prefer a token the user pasted manually; otherwise fall back to their
    # GitHub OAuth session token, so repos picked from "your repositories"
    # (including private ones) can be fetched without asking for a token again.
    token = payload.github_token or request.session.get("access_token")

    try:
        data = await fetch_repo_data(owner, repo, token)
    except GithubServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    try:
        analysis, token_usage = await analyze_repository(data)
    except LlmServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return AnalyzeResponse(
        user=GithubUserInfo.model_validate(data["user_info"]),
        repo=RepoInfo.model_validate(data["repo_info"]),
        languages=data["languages_pct"],
        analysis=analysis,
        token_usage=token_usage,
    )
