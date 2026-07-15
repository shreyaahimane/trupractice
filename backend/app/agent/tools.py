"""LangChain tools the agent can call to fetch real GitHub data.

Each tool only *retrieves* data — it never calls the LLM itself. The agent's
own reasoning (in graph.py) is what turns retrieved data into explanations,
summaries, or recommendations. This keeps tools simple, testable, and free of
nested LLM calls.

Tools are built per-request via `build_tools(token, login)` because each one
needs the current user's session access token — they can't be plain module-
level singletons.
"""

from typing import Any

from langchain_core.tools import tool
from langgraph.types import interrupt

from app.services.git_cli_service import (
    GitCliError,
    gh_pr_details_cli,
    git_blame_cli,
    git_diff_cli,
    git_log_cli,
)
from app.services.github_service import (
    GithubServiceError,
    fetch_all_accessible_repos,
    fetch_file_content,
    fetch_repo_commits_for_user,
    fetch_repo_data,
    fetch_repo_tree,
)

MAX_TREE_ENTRIES = 500
MAX_REPOS_LISTED = 50

DENIED_MESSAGE = (
    "The user did not approve this action, so it was not run. "
    "Do not retry it silently - tell the user it was skipped."
)


def _parse_full_name(repo_full_name: str) -> tuple[str, str]:
    if "/" not in repo_full_name:
        raise ValueError(
            f"'{repo_full_name}' isn't a valid repository name — it must be in 'owner/repo' format."
        )
    owner, _, name = repo_full_name.partition("/")
    if not owner or not name:
        raise ValueError(
            f"'{repo_full_name}' isn't a valid repository name — it must be in 'owner/repo' format."
        )
    return owner, name


def _format_tree(entries: list[dict[str, Any]], truncated: bool) -> str:
    if not entries:
        return "This repository appears to be empty."

    sorted_entries = sorted(entries, key=lambda e: e["path"])
    lines: list[str] = []
    for entry in sorted_entries[:MAX_TREE_ENTRIES]:
        depth = entry["path"].count("/")
        name = entry["path"].rsplit("/", 1)[-1]
        indent = "  " * depth
        suffix = "/" if entry["type"] == "dir" else ""
        lines.append(f"{indent}{name}{suffix}")

    if len(sorted_entries) > MAX_TREE_ENTRIES:
        lines.append(f"... and {len(sorted_entries) - MAX_TREE_ENTRIES} more entries (truncated for length)")
    if truncated:
        lines.append("(Note: GitHub truncated this tree because the repository is very large.)")
    return "\n".join(lines)


def build_tools(token: str, login: str, human_in_the_loop: bool = False) -> list[Any]:
    """Build the full toolset for one chat request, bound to this user's token.

    If `human_in_the_loop` is True, each tool pauses the graph via LangGraph's
    `interrupt()` right before it touches the GitHub API, handing the caller
    `{"tool": name, "args": {...}}`. The graph then stays paused until it's
    resumed with `Command(resume=<bool>)` - a falsy resume value skips the
    call entirely. This requires the compiled graph to have a checkpointer;
    the web chat leaves this False, so its tools always proceed immediately.
    """

    def _approved(tool_name: str, args: dict[str, Any]) -> bool:
        if not human_in_the_loop:
            return True
        decision = interrupt({"tool": tool_name, "args": args})
        return bool(decision)

    @tool
    async def list_my_repositories() -> str:
        """List the authenticated user's accessible GitHub repositories (owned,
        collaborator, and organization repos). Use this first when the user
        refers to "my repos" or "my project" without naming a specific one, or
        when you need to find the exact repo_full_name to use with other tools.
        """
        if not _approved("list_my_repositories", {}):
            return DENIED_MESSAGE
        try:
            repos = await fetch_all_accessible_repos(token)
        except GithubServiceError as exc:
            return f"Could not list repositories: {exc.message}"

        if not repos:
            return "This account has no accessible repositories."

        repos_sorted = sorted(repos, key=lambda r: r.get("updated_at") or "", reverse=True)
        lines = [
            f"- {r.get('full_name')} ({r.get('language') or 'unknown language'}, "
            f"{'private' if r.get('private') else 'public'})"
            for r in repos_sorted[:MAX_REPOS_LISTED]
        ]
        more = len(repos) - len(lines)
        if more > 0:
            lines.append(f"... and {more} more repositories")
        return "\n".join(lines)

    @tool
    async def get_repository_structure(repo_full_name: str) -> str:
        """Get the complete folder and file hierarchy of a repository.

        Args:
            repo_full_name: The repository in "owner/repo" format, e.g. "octocat/Hello-World".
        """
        if not _approved("get_repository_structure", {"repo_full_name": repo_full_name}):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            entries, truncated = await fetch_repo_tree(owner, repo, token)
        except GithubServiceError as exc:
            return f"Could not fetch the folder structure for {repo_full_name}: {exc.message}"
        return _format_tree(entries, truncated)

    @tool
    async def read_file_content(repo_full_name: str, file_path: str) -> str:
        """Read the raw source content of one specific file in a repository, so
        you can analyze its code, purpose, functions, and dependencies. Use
        get_repository_structure first if you're not sure of a file's exact path.

        Args:
            repo_full_name: The repository in "owner/repo" format.
            file_path: The exact path to the file within the repo, e.g. "src/auth.py".
        """
        if not _approved("read_file_content", {"repo_full_name": repo_full_name, "file_path": file_path}):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            content, truncated = await fetch_file_content(owner, repo, file_path, token)
        except GithubServiceError as exc:
            return f"Could not read '{file_path}' in {repo_full_name}: {exc.message}"

        if not content.strip():
            return f"'{file_path}' appears to be empty or is a binary file that can't be read as text."

        note = "\n\n(Note: file content was truncated for length.)" if truncated else ""
        return f"Contents of {file_path}:\n\n{content}{note}"

    @tool
    async def get_repository_overview(repo_full_name: str) -> str:
        """Get a repository's overall metadata: description, primary language,
        full language breakdown, README excerpt, dependency/manifest files
        (package.json, requirements.txt, etc.), and whether it has a Dockerfile
        or CI workflows. Use this to answer "what technologies are used" or
        "explain my whole repository" style questions.

        Args:
            repo_full_name: The repository in "owner/repo" format.
        """
        if not _approved("get_repository_overview", {"repo_full_name": repo_full_name}):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            data = await fetch_repo_data(owner, repo, token)
        except GithubServiceError as exc:
            return f"Could not fetch an overview for {repo_full_name}: {exc.message}"

        repo_info = data["repo_info"]
        lines = [
            f"Repository: {repo_info.get('full_name')}",
            f"Description: {repo_info.get('description') or 'N/A'}",
            f"Primary language: {repo_info.get('language') or 'N/A'}",
            f"Language breakdown (%): {data['languages_pct']}",
            f"Has Dockerfile: {data['has_dockerfile']}",
            f"Has CI workflows: {data['has_ci_workflows']}",
        ]
        if data["manifest_files"]:
            lines.append("\nDependency/manifest files found:")
            for name, content in data["manifest_files"].items():
                lines.append(f"\n--- {name} ---\n{content}")
        else:
            lines.append("\nNo dependency manifest files found at the repo root.")

        if data["readme_text"]:
            lines.append(f"\n--- README excerpt ---\n{data['readme_text']}")
        else:
            lines.append("\nNo README available.")

        return "\n".join(lines)

    @tool
    async def get_recent_commits(repo_full_name: str) -> str:
        """Get this user's recent commits in a specific repository, including
        commit messages, dates, and which files each commit changed with
        addition/deletion counts. Use this for "explain my last commits" or
        "what have I been working on" style questions.

        Args:
            repo_full_name: The repository in "owner/repo" format.
        """
        if not _approved("get_recent_commits", {"repo_full_name": repo_full_name}):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            _repo_info, commits, truncated = await fetch_repo_commits_for_user(token, owner, repo, login)
        except GithubServiceError as exc:
            return f"Could not fetch commits for {repo_full_name}: {exc.message}"

        if not commits:
            return f"No commits authored by this user were found in {repo_full_name}."

        lines = [f"Recent commits by this user in {repo_full_name}:"]
        for commit in commits:
            files = ", ".join(f["filename"] for f in commit["files"][:8])
            more = len(commit["files"]) - 8
            if more > 0:
                files += f" (+{more} more)"
            lines.append(
                f"\n- [{commit['sha'][:7]}] {commit['message']} ({commit['date']})\n"
                f"  +{commit['additions']} -{commit['deletions']} in: {files or 'no file details'}"
            )
        if truncated:
            lines.append("\n(Note: more commits exist beyond this list.)")
        return "\n".join(lines)

    @tool
    async def git_log(repo_full_name: str, ref: str = "", path: str = "", max_count: int = 20) -> str:
        """Get real commit history via the `git log` CLI (not the REST API) —
        use this instead of get_recent_commits when you need history for a
        SPECIFIC branch/tag other than the default, history scoped to one
        file's path (to see every commit that touched it, by anyone), or when
        get_recent_commits doesn't cover what's needed. Unlike
        get_recent_commits, this is not limited to commits by the current user.

        Args:
            repo_full_name: The repository in "owner/repo" format.
            ref: Optional branch, tag, or commit to start from (default: the repo's default branch).
            path: Optional file path to scope history to just that file.
            max_count: Maximum number of commits to return (default 20).
        """
        args = {"repo_full_name": repo_full_name, "ref": ref, "path": path, "max_count": max_count}
        if not _approved("git_log", args):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            return await git_log_cli(owner, repo, token, ref or None, path or None, max_count)
        except GitCliError as exc:
            return f"Could not run git log on {repo_full_name}: {exc.message}"

    @tool
    async def git_blame(repo_full_name: str, file_path: str, ref: str = "") -> str:
        """Get line-by-line authorship for one file via `git blame` — which
        commit and author last touched each line, and that commit's summary.
        This is NOT available from the GitHub REST API; use this for "who
        wrote this line/function" or "when was this part of the file changed"
        style questions. Use get_repository_structure first if you don't know
        the exact file path.

        Args:
            repo_full_name: The repository in "owner/repo" format.
            file_path: The exact path to the file within the repo.
            ref: Optional branch, tag, or commit to blame at (default: the repo's default branch).
        """
        args = {"repo_full_name": repo_full_name, "file_path": file_path, "ref": ref}
        if not _approved("git_blame", args):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            return await git_blame_cli(owner, repo, token, file_path, ref or None)
        except GitCliError as exc:
            return f"Could not run git blame on {file_path} in {repo_full_name}: {exc.message}"

    @tool
    async def git_diff_between_refs(repo_full_name: str, base_ref: str, head_ref: str, path: str = "") -> str:
        """Get the actual unified diff between two branches, tags, or commits
        via `git diff` — full patch text, not just a file list. Use this for
        "what changed between X and Y" style questions. Only the most recent
        history is available to this tool, so very old refs may not be found.

        Args:
            repo_full_name: The repository in "owner/repo" format.
            base_ref: The starting branch/tag/commit.
            head_ref: The ending branch/tag/commit to compare against base_ref.
            path: Optional file path to scope the diff to just that file.
        """
        args = {"repo_full_name": repo_full_name, "base_ref": base_ref, "head_ref": head_ref, "path": path}
        if not _approved("git_diff_between_refs", args):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            return await git_diff_cli(owner, repo, token, base_ref, head_ref, path or None)
        except GitCliError as exc:
            return f"Could not diff {base_ref}..{head_ref} in {repo_full_name}: {exc.message}"

    @tool
    async def get_pull_request_details(repo_full_name: str, pr_number: int) -> str:
        """Get rich detail on one pull request via the `gh` CLI: full
        description, review decisions (approved/changes-requested/who
        reviewed), and comments — not just title/state/merged like the basic
        repo browsing gives you. Use this when the user asks about a specific
        PR's discussion, reviews, or feedback.

        Args:
            repo_full_name: The repository in "owner/repo" format.
            pr_number: The pull request number.
        """
        args = {"repo_full_name": repo_full_name, "pr_number": pr_number}
        if not _approved("get_pull_request_details", args):
            return DENIED_MESSAGE
        try:
            owner, repo = _parse_full_name(repo_full_name)
        except ValueError as exc:
            return str(exc)
        try:
            return await gh_pr_details_cli(owner, repo, token, pr_number)
        except GitCliError as exc:
            return f"Could not fetch PR #{pr_number} details for {repo_full_name}: {exc.message}"

    return [
        list_my_repositories,
        get_repository_structure,
        read_file_content,
        get_repository_overview,
        get_recent_commits,
        git_log,
        git_blame,
        git_diff_between_refs,
        get_pull_request_details,
    ]
