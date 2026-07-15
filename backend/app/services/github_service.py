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
        # "token" is the classic, universally-compatible scheme for both personal
        # access tokens and OAuth app tokens — some tokens have been observed
        # getting spurious 401s from GitHub with "Bearer" despite being valid.
        headers["Authorization"] = f"token {token}"
    return headers


def _extract_github_error_message(response: httpx.Response) -> str:
    """Pull a clean message out of a GitHub error response.

    GitHub error responses are normally JSON with a `message` field, but on
    outages, abuse-detection blocks, or CDN-level failures it can send an HTML
    page instead — never surface that raw body to users.
    """
    try:
        data = response.json()
    except ValueError:
        return "Unexpected response from GitHub."
    if isinstance(data, dict) and data.get("message"):
        return str(data["message"])[:200]
    return "Unexpected response from GitHub."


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
            response.status_code, f"GitHub API error ({response.status_code}): {_extract_github_error_message(response)}"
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


ACTIVITY_REPO_LIMIT = 8
USER_COMMITS_PER_REPO_LIMIT = 20
USER_PULL_REQUESTS_LIMIT = 50
REPOS_PER_PAGE = 100
MAX_REPO_PAGES = 20  # safety cap: up to 2000 repos


async def fetch_all_accessible_repos(token: str) -> list[dict[str, Any]]:
    """Fetch every repo (public + private, owned + collaborator + org member) visible to this token."""
    headers = _build_headers(token)
    headers["Accept"] = "application/vnd.github+json"

    all_repos: list[dict[str, Any]] = []
    url: Optional[str] = (
        f"{GITHUB_API_BASE}/user/repos"
        f"?sort=updated&per_page={REPOS_PER_PAGE}"
        "&affiliation=owner,collaborator,organization_member&visibility=all"
    )

    async with httpx.AsyncClient(timeout=15.0) as client:
        for _ in range(MAX_REPO_PAGES):
            if not url:
                break
            try:
                response = await client.get(url, headers=headers)
            except httpx.HTTPError as exc:
                raise GithubServiceError(502, f"Failed to reach GitHub API: {exc}") from exc

            if response.status_code == 401:
                raise GithubServiceError(401, "Invalid or expired GitHub token.")
            if response.status_code >= 400:
                raise GithubServiceError(
                    response.status_code,
                    f"GitHub API error ({response.status_code}): {_extract_github_error_message(response)}",
                )

            page = response.json()
            if not isinstance(page, list):
                break
            all_repos.extend(page)

            # The Link header's "next" rel is the authoritative signal for whether
            # more pages exist — trust it over guessing from the page size, since a
            # short-but-not-final page would otherwise be truncated incorrectly.
            url = response.links.get("next", {}).get("url")

    # De-duplicate: a repo can appear under more than one affiliation (e.g. owner
    # of an org you're also a member of), and GitHub doesn't dedupe across pages.
    deduped: dict[int, dict[str, Any]] = {}
    for repo in all_repos:
        repo_id = repo.get("id")
        if repo_id is not None:
            deduped[repo_id] = repo
    return list(deduped.values())


COMMIT_STATS_CONCURRENCY = 10


async def _fetch_commit_stats(
    client: httpx.AsyncClient, owner: str, repo: str, sha: str, semaphore: asyncio.Semaphore
) -> tuple[int, int]:
    async with semaphore:
        try:
            detail = await _request(client, f"/repos/{owner}/{repo}/commits/{sha}", "Commit")
        except GithubServiceError:
            return (0, 0)
    stats = detail.get("stats") or {}
    return (stats.get("additions", 0), stats.get("deletions", 0))


async def _fetch_user_commits_for_repo(
    client: httpx.AsyncClient, owner: str, repo: str, login: str, semaphore: asyncio.Semaphore
) -> list[dict[str, Any]]:
    try:
        commits = await _request(
            client,
            f"/repos/{owner}/{repo}/commits?author={login}&per_page={USER_COMMITS_PER_REPO_LIMIT}",
            "Commits",
        )
    except GithubServiceError:
        return []
    if not isinstance(commits, list):
        return []

    summarized = []
    for commit in commits:
        info = commit.get("commit", {})
        message = (info.get("message") or "").split("\n")[0][:200]
        author = (info.get("author") or {}).get("name") or "Unknown"
        date = (info.get("author") or {}).get("date", "")
        sha = commit.get("sha", "")
        if message and sha:
            summarized.append(
                {
                    "sha": sha,
                    "message": message,
                    "author": author,
                    "date": date,
                    "html_url": commit.get("html_url"),
                }
            )

    stats_results = await asyncio.gather(
        *(_fetch_commit_stats(client, owner, repo, entry["sha"], semaphore) for entry in summarized)
    )
    for entry, (additions, deletions) in zip(summarized, stats_results):
        entry["additions"] = additions
        entry["deletions"] = deletions

    return summarized


async def _fetch_user_pull_requests(client: httpx.AsyncClient, login: str) -> dict[str, Any]:
    try:
        result = await _request(
            client,
            f"/search/issues?q=author:{login}+type:pr&per_page={USER_PULL_REQUESTS_LIMIT}"
            "&sort=updated&order=desc",
            "Pull requests",
        )
    except GithubServiceError:
        return {"total": 0, "merged": 0, "open": 0, "closed": 0, "items": []}

    items = result.get("items", []) if isinstance(result, dict) else []
    merged = sum(1 for item in items if (item.get("pull_request") or {}).get("merged_at"))
    open_count = sum(1 for item in items if item.get("state") == "open")
    closed = len(items) - merged - open_count

    summarized = []
    for item in items[:30]:
        repo_url = item.get("repository_url") or ""
        repo_full_name = "/".join(repo_url.split("/")[-2:]) if repo_url else ""
        summarized.append(
            {
                "title": item.get("title", ""),
                "repo": repo_full_name,
                "merged": bool((item.get("pull_request") or {}).get("merged_at")),
                "state": item.get("state", ""),
            }
        )

    return {
        "total": result.get("total_count", len(items)) if isinstance(result, dict) else len(items),
        "merged": merged,
        "open": open_count,
        "closed": closed,
        "items": summarized,
    }


async def fetch_user_activity(token: str, login: str, repos: list[dict[str, Any]]) -> dict[str, Any]:
    top_repos = repos[:ACTIVITY_REPO_LIMIT]
    headers = _build_headers(token)
    semaphore = asyncio.Semaphore(COMMIT_STATS_CONCURRENCY)

    async with httpx.AsyncClient(base_url=GITHUB_API_BASE, headers=headers, timeout=15.0) as client:
        repo_commit_results, pull_requests = await asyncio.gather(
            asyncio.gather(
                *(
                    _fetch_user_commits_for_repo(client, repo["owner"]["login"], repo["name"], login, semaphore)
                    for repo in top_repos
                )
            ),
            _fetch_user_pull_requests(client, login),
        )

    repos_activity = []
    total_commits = 0
    commit_samples: list[dict[str, str]] = []
    for repo, commits in zip(top_repos, repo_commit_results):
        total_commits += len(commits)
        repos_activity.append(
            {
                "name": repo["name"],
                "full_name": repo.get("full_name"),
                "html_url": repo.get("html_url"),
                "language": repo.get("language"),
                "commit_count": len(commits),
                "commits": commits,
            }
        )
        for commit in commits[:5]:
            commit_samples.append({"repo": repo["name"], "message": commit["message"], "date": commit["date"]})

    repos_activity.sort(key=lambda entry: entry["commit_count"], reverse=True)

    return {
        "repos_activity": repos_activity,
        "total_commits": total_commits,
        "commit_samples": commit_samples,
        "pull_requests": pull_requests,
        "repos_considered": len(top_repos),
        "repos_owned": len(repos),
    }


REPO_COMMITS_DETAIL_LIMIT = 50
REPO_COMMITS_PER_PAGE = 100


async def _fetch_commit_full_detail(
    client: httpx.AsyncClient, owner: str, repo: str, sha: str, semaphore: asyncio.Semaphore
) -> dict[str, Any]:
    async with semaphore:
        try:
            return await _request(client, f"/repos/{owner}/{repo}/commits/{sha}", "Commit")
        except GithubServiceError:
            return {}


async def fetch_repo_commits_for_user(
    token: str, owner: str, repo: str, login: str
) -> tuple[dict[str, Any], list[dict[str, Any]], bool]:
    """Fetch this one repo's metadata plus up to REPO_COMMITS_DETAIL_LIMIT commits
    authored by `login` in it — fully paginated, with per-commit files + stats.
    Returns (repo_info, commits, truncated).
    """
    headers = _build_headers(token)

    async with httpx.AsyncClient(base_url=GITHUB_API_BASE, headers=headers, timeout=15.0) as client:
        try:
            repo_info = await _request(client, f"/repos/{owner}/{repo}", f"Repository '{owner}/{repo}'")
        except GithubServiceError:
            raise

        commits_raw: list[dict[str, Any]] = []
        url: Optional[str] = (
            f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits"
            f"?author={login}&per_page={REPO_COMMITS_PER_PAGE}"
        )
        while url and len(commits_raw) < REPO_COMMITS_DETAIL_LIMIT:
            try:
                response = await client.get(url)
            except httpx.HTTPError as exc:
                raise GithubServiceError(502, f"Failed to reach GitHub API: {exc}") from exc
            if response.status_code == 401:
                raise GithubServiceError(401, "Invalid or expired GitHub token.")
            if response.status_code >= 400:
                raise GithubServiceError(
                    response.status_code,
                    f"GitHub API error ({response.status_code}): {_extract_github_error_message(response)}",
                )
            page = response.json()
            if not isinstance(page, list):
                break
            commits_raw.extend(page)
            url = response.links.get("next", {}).get("url")

        truncated = len(commits_raw) > REPO_COMMITS_DETAIL_LIMIT or url is not None
        commits_raw = commits_raw[:REPO_COMMITS_DETAIL_LIMIT]

        semaphore = asyncio.Semaphore(COMMIT_STATS_CONCURRENCY)
        details = await asyncio.gather(
            *(_fetch_commit_full_detail(client, owner, repo, c.get("sha", ""), semaphore) for c in commits_raw)
        )

    commits: list[dict[str, Any]] = []
    for commit, detail in zip(commits_raw, details):
        info = commit.get("commit", {})
        message = (info.get("message") or "").split("\n")[0][:300]
        author = (info.get("author") or {}).get("name") or "Unknown"
        date = (info.get("author") or {}).get("date", "")
        sha = commit.get("sha", "")
        if not sha or not message:
            continue

        stats = detail.get("stats") or {}
        files = [
            {
                "filename": f.get("filename", ""),
                "additions": f.get("additions", 0),
                "deletions": f.get("deletions", 0),
                "status": f.get("status", ""),
            }
            for f in (detail.get("files") or [])
        ]
        commits.append(
            {
                "sha": sha,
                "message": message,
                "author": author,
                "date": date,
                "html_url": commit.get("html_url"),
                "additions": stats.get("additions", 0),
                "deletions": stats.get("deletions", 0),
                "files": files,
            }
        )

    return repo_info, commits, truncated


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


async def fetch_repo_tree(owner: str, repo: str, token: Optional[str]) -> tuple[list[dict[str, Any]], bool]:
    """Fetch the full recursive file/folder listing for a repo's default branch.

    Uses the Git Trees API (one call, recursive=1) rather than walking the
    Contents API directory-by-directory, which would take one request per folder.
    """
    headers = _build_headers(token)
    async with httpx.AsyncClient(base_url=GITHUB_API_BASE, headers=headers, timeout=20.0) as client:
        repo_info = await _request(client, f"/repos/{owner}/{repo}", f"Repository '{owner}/{repo}'")
        default_branch = repo_info.get("default_branch") or "main"

        branch_commit = await _request(
            client, f"/repos/{owner}/{repo}/commits/{default_branch}", f"Branch '{default_branch}'"
        )
        tree_sha = ((branch_commit.get("commit") or {}).get("tree") or {}).get("sha")
        if not tree_sha:
            return [], False

        tree_data = await _request(
            client, f"/repos/{owner}/{repo}/git/trees/{tree_sha}?recursive=1", "Repository tree"
        )

    entries = [
        {
            "path": entry["path"],
            "type": "dir" if entry.get("type") == "tree" else "file",
            "size": entry.get("size", 0),
        }
        for entry in (tree_data.get("tree") or [])
        if isinstance(entry, dict) and entry.get("path")
    ]
    return entries, bool(tree_data.get("truncated"))


FILE_CONTENT_CHAR_LIMIT = 8000


async def fetch_file_content(owner: str, repo: str, path: str, token: Optional[str]) -> tuple[str, bool]:
    """Fetch and decode a single file's content. Returns (content, was_truncated)."""
    headers = _build_headers(token)
    async with httpx.AsyncClient(base_url=GITHUB_API_BASE, headers=headers, timeout=15.0) as client:
        file_json = await _request(client, f"/repos/{owner}/{repo}/contents/{path}", f"File '{path}'")

    if isinstance(file_json, list):
        raise GithubServiceError(400, f"'{path}' is a directory, not a file.")

    content = _decode_content(file_json)
    truncated = len(content) > FILE_CONTENT_CHAR_LIMIT
    return content[:FILE_CONTENT_CHAR_LIMIT], truncated
