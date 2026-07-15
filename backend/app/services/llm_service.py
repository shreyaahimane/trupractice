import json
from typing import Any

from openai import (
    APIError,
    AsyncOpenAI,
    AuthenticationError,
    RateLimitError as OpenAIRateLimitError,
)

from app.config import settings
from app.models.schemas import AnalysisResult, TokenUsage
from app.services.github_service import USER_COMMITS_PER_REPO_LIMIT

SYSTEM_PROMPT = (
    "You are an expert software engineering analyst. Given metadata about a GitHub "
    "repository (README excerpt, dependency/manifest file contents, language "
    "breakdown, topics, build/CI signals, recent commit history, and pull request "
    "activity), infer the developer skills demonstrated, the technology stack used, "
    "and write a concise 4-5 line summary of the skills a developer would gain or "
    "demonstrate by working on this repository. Use the commit messages and pull "
    "request activity as evidence of real working habits — for example, frequent "
    "small commits vs. large ones, use of pull requests for code review, and commit "
    "message quality can indicate version control and collaboration skills. Be "
    "specific and ground every claim in the provided evidence — do not invent "
    "frameworks, tools, or databases that aren't indicated by the data. If evidence "
    "for a skill is thin, omit it rather than guessing."
)

ANALYSIS_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "skill_card": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "skill": {"type": "string"},
                    "level": {
                        "type": "string",
                        "enum": ["Beginner", "Intermediate", "Advanced"],
                    },
                    "evidence": {"type": "string"},
                },
                "required": ["skill", "level", "evidence"],
                "additionalProperties": False,
            },
        },
        "tech_stack": {
            "type": "object",
            "properties": {
                "languages": {"type": "array", "items": {"type": "string"}},
                "frameworks": {"type": "array", "items": {"type": "string"}},
                "tools": {"type": "array", "items": {"type": "string"}},
                "databases": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["languages", "frameworks", "tools", "databases"],
            "additionalProperties": False,
        },
        "summary": {"type": "string"},
    },
    "required": ["skill_card", "tech_stack", "summary"],
    "additionalProperties": False,
}


ACTIVITY_SYSTEM_PROMPT = (
    "You are an expert software engineering analyst. Given a summary of a GitHub "
    "user's activity across several of their own repositories (primary languages "
    "used, how many commits they authored in each repo, and their pull request "
    "history including merge outcomes), infer the developer skills this person "
    "demonstrates, the technology stack they work with, and write a concise 4-5 "
    "line summary of their overall skill profile as a developer. Use commit volume "
    "distribution across repos, commit message style, and pull request merge rates "
    "as evidence of real working habits — for example, consistent contribution "
    "across many repos vs. one dominant repo, or a high PR merge rate indicating "
    "review discipline. Be specific and ground every claim in the provided "
    "evidence — do not invent frameworks, tools, or databases that aren't "
    "indicated by the data. If evidence for a skill is thin, omit it rather than "
    "guessing."
)


class LlmServiceError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)


def _build_context(data: dict[str, Any]) -> str:
    repo_info = data["repo_info"]
    languages_pct = data["languages_pct"]
    manifest_files = data["manifest_files"]

    lines = [
        f"Repository: {repo_info.get('full_name')}",
        f"Description: {repo_info.get('description') or 'N/A'}",
        f"Primary language: {repo_info.get('language') or 'N/A'}",
        f"Topics: {', '.join(repo_info.get('topics') or []) or 'N/A'}",
        f"Stars: {repo_info.get('stargazers_count', 0)}, Forks: {repo_info.get('forks_count', 0)}",
        f"Language breakdown (% of code): {json.dumps(languages_pct)}",
        f"Has Dockerfile: {data['has_dockerfile']}",
        f"Has CI workflows (.github/workflows): {data['has_ci_workflows']}",
    ]

    if manifest_files:
        lines.append("\nManifest / dependency files found:")
        for name, content in manifest_files.items():
            lines.append(f"\n--- {name} ---\n{content}")
    else:
        lines.append("\nNo dependency manifest files found at repo root.")

    if data["readme_text"]:
        lines.append(f"\n--- README excerpt ---\n{data['readme_text']}")
    else:
        lines.append("\nNo README available.")

    commits = data.get("commits") or []
    if commits:
        lines.append(f"\nRecent commits ({len(commits)} fetched, most recent first):")
        for commit in commits:
            lines.append(f"- {commit['message']} (by {commit['author']})")
    else:
        lines.append("\nNo commit history available.")

    pull_requests = data.get("pull_requests") or []
    if pull_requests:
        merged = sum(1 for pr in pull_requests if pr["merged"])
        open_count = sum(1 for pr in pull_requests if pr["state"] == "open")
        closed_unmerged = len(pull_requests) - merged - open_count
        lines.append(
            f"\nPull requests ({len(pull_requests)} fetched: {merged} merged, "
            f"{open_count} open, {closed_unmerged} closed without merging):"
        )
        for pr in pull_requests:
            status = "merged" if pr["merged"] else pr["state"]
            lines.append(f"- [{status}] {pr['title']}")
    else:
        lines.append("\nNo pull request activity found.")

    return "\n".join(lines)


async def _run_analysis(system_prompt: str, context: str) -> tuple[AnalysisResult, TokenUsage]:
    if not settings.openai_api_key:
        raise LlmServiceError(500, "OPENAI_API_KEY is not configured on the server.")

    client = AsyncOpenAI(api_key=settings.openai_api_key)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": context},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "repo_analysis",
                    "schema": ANALYSIS_JSON_SCHEMA,
                    "strict": True,
                },
            },
            temperature=0.3,
        )
    except AuthenticationError as exc:
        raise LlmServiceError(500, "Invalid OpenAI API key configured on the server.") from exc
    except OpenAIRateLimitError as exc:
        raise LlmServiceError(429, "OpenAI rate limit or quota exceeded. Try again later.") from exc
    except APIError as exc:
        raise LlmServiceError(502, f"OpenAI API error: {exc}") from exc

    usage = response.usage
    token_usage = TokenUsage(
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
        total_tokens=usage.total_tokens if usage else 0,
    )
    if usage:
        print(
            f"[OpenAI usage] model={settings.openai_model} "
            f"input_tokens={usage.prompt_tokens} "
            f"output_tokens={usage.completion_tokens} "
            f"total_tokens={usage.total_tokens}"
        )

    content = response.choices[0].message.content
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise LlmServiceError(502, "Failed to parse the analysis response from OpenAI.") from exc

    return AnalysisResult(**parsed), token_usage


async def analyze_repository(data: dict[str, Any]) -> tuple[AnalysisResult, TokenUsage]:
    return await _run_analysis(SYSTEM_PROMPT, _build_context(data))


def _build_activity_context(user: dict[str, Any], activity: dict[str, Any]) -> str:
    lines = [
        f"GitHub user: {user.get('login')}",
        f"Public repos: {user.get('public_repos', 0)}",
        f"Repos owned: {activity['repos_owned']}, repos analyzed (most recently updated): "
        f"{len(activity['repos_activity'])}",
        f"Total commits authored (across analyzed repos, most recent {USER_COMMITS_PER_REPO_LIMIT} each): "
        f"{activity['total_commits']}",
    ]

    repos_activity = activity["repos_activity"]
    if repos_activity:
        lines.append("\nCommit activity by repo (most active first):")
        for repo in repos_activity:
            lang = repo.get("language") or "N/A"
            lines.append(f"- {repo['name']} ({lang}): {repo['commit_count']} commits authored")
    else:
        lines.append("\nNo commit activity found in the analyzed repos.")

    commit_samples = activity.get("commit_samples") or []
    if commit_samples:
        lines.append("\nSample commit messages:")
        for commit in commit_samples[:40]:
            lines.append(f"- [{commit['repo']}] {commit['message']}")

    pull_requests = activity["pull_requests"]
    lines.append(
        f"\nPull requests authored (all repos, total {pull_requests['total']}): "
        f"{pull_requests['merged']} merged, {pull_requests['open']} open, "
        f"{pull_requests['closed']} closed without merging"
    )
    if pull_requests["items"]:
        lines.append("\nSample pull requests:")
        for pr in pull_requests["items"][:20]:
            status = "merged" if pr["merged"] else pr["state"]
            lines.append(f"- [{status}] {pr['repo']}: {pr['title']}")

    return "\n".join(lines)


async def analyze_user_activity(
    user: dict[str, Any], activity: dict[str, Any]
) -> tuple[AnalysisResult, TokenUsage]:
    return await _run_analysis(ACTIVITY_SYSTEM_PROMPT, _build_activity_context(user, activity))


COMMIT_ANALYSIS_SYSTEM_PROMPT = (
    "You are an expert code reviewer. For each commit provided (its message, the "
    "files it changed, and its line addition/deletion counts), write a single "
    "concise sentence (max ~25 words) describing the concrete work done in that "
    "commit. Ground the analysis in the message and changed files — do not invent "
    "functionality that isn't implied by them. Return exactly one entry per commit, "
    "matched by sha."
)

COMMIT_ANALYSIS_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "commit_analyses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sha": {"type": "string"},
                    "analysis": {"type": "string"},
                },
                "required": ["sha", "analysis"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["commit_analyses"],
    "additionalProperties": False,
}


def _build_commit_analysis_context(repo_full_name: str, commits: list[dict[str, Any]]) -> str:
    lines = [f"Repository: {repo_full_name}", f"Commits ({len(commits)}):"]
    for commit in commits:
        files = commit.get("files") or []
        file_names = ", ".join(f["filename"] for f in files[:10]) or "N/A"
        more = f" (+{len(files) - 10} more files)" if len(files) > 10 else ""
        lines.append(
            f"\n- sha: {commit['sha']}\n"
            f"  message: {commit['message']}\n"
            f"  files changed: {file_names}{more}\n"
            f"  stats: +{commit['additions']} -{commit['deletions']}"
        )
    return "\n".join(lines)


async def analyze_commits(repo_full_name: str, commits: list[dict[str, Any]]) -> tuple[dict[str, str], TokenUsage]:
    empty_usage = TokenUsage(input_tokens=0, output_tokens=0, total_tokens=0)
    if not commits:
        return {}, empty_usage
    if not settings.openai_api_key:
        raise LlmServiceError(500, "OPENAI_API_KEY is not configured on the server.")

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    context = _build_commit_analysis_context(repo_full_name, commits)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": COMMIT_ANALYSIS_SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "commit_analysis",
                    "schema": COMMIT_ANALYSIS_JSON_SCHEMA,
                    "strict": True,
                },
            },
            temperature=0.3,
        )
    except AuthenticationError as exc:
        raise LlmServiceError(500, "Invalid OpenAI API key configured on the server.") from exc
    except OpenAIRateLimitError as exc:
        raise LlmServiceError(429, "OpenAI rate limit or quota exceeded. Try again later.") from exc
    except APIError as exc:
        raise LlmServiceError(502, f"OpenAI API error: {exc}") from exc

    usage = response.usage
    token_usage = TokenUsage(
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
        total_tokens=usage.total_tokens if usage else 0,
    )
    if usage:
        print(
            f"[OpenAI usage] model={settings.openai_model} "
            f"input_tokens={usage.prompt_tokens} "
            f"output_tokens={usage.completion_tokens} "
            f"total_tokens={usage.total_tokens}"
        )

    content = response.choices[0].message.content
    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, TypeError) as exc:
        raise LlmServiceError(502, "Failed to parse the commit analysis response from OpenAI.") from exc

    analyses = {
        entry["sha"]: entry["analysis"]
        for entry in parsed.get("commit_analyses", [])
        if isinstance(entry, dict) and "sha" in entry
    }
    return analyses, token_usage
