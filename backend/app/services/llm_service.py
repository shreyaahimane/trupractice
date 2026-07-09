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


async def analyze_repository(data: dict[str, Any]) -> tuple[AnalysisResult, TokenUsage]:
    if not settings.openai_api_key:
        raise LlmServiceError(500, "OPENAI_API_KEY is not configured on the server.")

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    context = _build_context(data)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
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
