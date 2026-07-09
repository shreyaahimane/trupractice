import asyncio
import base64
from typing import Any, Optional

import httpx

GITHUB_API_BASE = "https://api.github.com"

MANIFEST_FILES = [
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "Pipfile",
    "go.mod",
    "Cargo.toml",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "Gemfile",
    "composer.json",
]

README_CHAR_LIMIT = 3000
MANIFEST_CHAR_LIMIT = 1500
COMMIT_LIMIT = 30
PULL_REQUEST_LIMIT = 20


class GithubServiceError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)


class NotFoundError(GithubServiceError):
    def __init__(self, message: str):
        super().__init__(404, message)


class RateLimitError(GithubServiceError):
    def __init__(self):
        super().__init__(
            429,
            "GitHub API rate limit exceeded. Provide a personal access token to "
            "increase the limit and try again.",
        )


def _build_headers(token: Optional[str]) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-profile-analyzer",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


async def _request(client: httpx.AsyncClient, path: str, subject: str = "Resource") -> Any:
    try:
        response = await client.get(path)
    except httpx.HTTPError as exc:
        raise GithubServiceError(502, f"Failed to reach GitHub API: {exc}") from exc

    if response.status_code == 404:
        raise NotFoundError(f"{subject} not found on GitHub.")
    if response.status_code == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
        raise RateLimitError()
    if response.status_code == 401:
        raise GithubServiceError(401, "Invalid GitHub token provided.")
    if response.status_code >= 400:
        raise GithubServiceError(
            response.status_code, f"GitHub API error ({response.status_code}): {response.text[:200]}"
        )
    return response.json()


def _decode_content(file_json: dict) -> str:
    content = file_json.get("content", "")
    encoding = file_json.get("encoding", "base64")
    if encoding != "base64" or not content:
        return content or ""
    try:
        return base64.b64decode(content).decode("utf-8", errors="ignore")
    except (ValueError, UnicodeDecodeError):
        return ""


def compute_language_percentages(languages: dict[str, int]) -> dict[str, float]:
    total = sum(languages.values())
    if total <= 0:
        return {}
    ranked = sorted(languages.items(), key=lambda item: item[1], reverse=True)
    return {name: round(count / total * 100, 1) for name, count in ranked}


async def _fetch_manifest_files(
    client: httpx.AsyncClient, owner: str, repo: str, root_contents: list[dict]
) -> dict[str, str]:
    file_names = {
        entry["name"]
        for entry in root_contents
        if isinstance(entry, dict) and entry.get("type") == "file" and entry.get("name") in MANIFEST_FILES
    }
    if not file_names:
        return {}

    async def fetch_one(name: str) -> tuple[str, Optional[str]]:
        try:
            file_json = await _request(client, f"/repos/{owner}/{repo}/contents/{name}", name)
            return name, _decode_content(file_json)[:MANIFEST_CHAR_LIMIT]
        except GithubServiceError:
            return name, None

    results = await asyncio.gather(*(fetch_one(name) for name in file_names))
    return {name: content for name, content in results if content}


async def _fetch_ci_signal(client: httpx.AsyncClient, owner: str, repo: str, root_contents: list[dict]) -> bool:
    has_github_dir = any(
        isinstance(entry, dict) and entry.get("name") == ".github" and entry.get("type") == "dir"
        for entry in root_contents
    )
    if not has_github_dir:
        return False
    try:
        workflows = await _request(client, f"/repos/{owner}/{repo}/contents/.github/workflows", "Workflows")
        return isinstance(workflows, list) and len(workflows) > 0
    except GithubServiceError:
        return False


async def _fetch_commits(client: httpx.AsyncClient, owner: str, repo: str) -> list[dict[str, str]]:
    try:
        commits = await _request(
            client, f"/repos/{owner}/{repo}/commits?per_page={COMMIT_LIMIT}", "Commits"
        )
    except GithubServiceError:
        return []
    if not isinstance(commits, list):
        return []

    summarized = []
    for commit in commits:
        info = commit.get("commit", {})
        message = (info.get("message") or "").split("\n")[0][:200]
        author = (info.get("author") or {}).get("name", "Unknown")
        date = (info.get("author") or {}).get("date", "")
        if message:
            summarized.append({"message": message, "author": author, "date": date})
    return summarized


async def _fetch_pull_requests(client: httpx.AsyncClient, owner: str, repo: str) -> list[dict[str, Any]]:
    try:
        pulls = await _request(
            client,
            f"/repos/{owner}/{repo}/pulls?state=all&per_page={PULL_REQUEST_LIMIT}&sort=updated&direction=desc",
            "Pull requests",
        )
    except GithubServiceError:
        return []
    if not isinstance(pulls, list):
        return []

    return [
        {
            "title": pr.get("title", ""),
            "state": pr.get("state", ""),
            "merged": pr.get("merged_at") is not None,
        }
        for pr in pulls
    ]


async def fetch_repo_data(owner: str, repo: str, token: Optional[str]) -> dict[str, Any]:
    headers = _build_headers(token)
    async with httpx.AsyncClient(
        base_url=GITHUB_API_BASE, headers=headers, timeout=15.0, follow_redirects=True
    ) as client:
        repo_info, user_info = await asyncio.gather(
            _request(client, f"/repos/{owner}/{repo}", f"Repository '{owner}/{repo}'"),
            _request(client, f"/users/{owner}", f"User '{owner}'"),
        )

        try:
            languages = await _request(client, f"/repos/{owner}/{repo}/languages", "Languages")
        except NotFoundError:
            languages = {}

        try:
            root_contents = await _request(client, f"/repos/{owner}/{repo}/contents", "Root contents")
            if not isinstance(root_contents, list):
                root_contents = []
        except NotFoundError:
            root_contents = []

        try:
            readme_json = await _request(client, f"/repos/{owner}/{repo}/readme", "README")
            readme_text = _decode_content(readme_json)[:README_CHAR_LIMIT]
        except NotFoundError:
            readme_text = ""

        manifest_files, has_ci_workflows, commits, pull_requests = await asyncio.gather(
            _fetch_manifest_files(client, owner, repo, root_contents),
            _fetch_ci_signal(client, owner, repo, root_contents),
            _fetch_commits(client, owner, repo),
            _fetch_pull_requests(client, owner, repo),
        )

        has_dockerfile = any(
            isinstance(entry, dict) and entry.get("name") == "Dockerfile" and entry.get("type") == "file"
            for entry in root_contents
        )

    return {
        "repo_info": repo_info,
        "user_info": user_info,
        "languages_pct": compute_language_percentages(languages),
        "readme_text": readme_text,
        "manifest_files": manifest_files,
        "has_dockerfile": has_dockerfile,
        "has_ci_workflows": has_ci_workflows,
        "commits": commits,
        "pull_requests": pull_requests,
    }
