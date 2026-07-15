"""Runs real `git` / `gh` CLI commands for capabilities the GitHub REST API
can't provide cleanly (line-level blame, arbitrary ref-to-ref diffs, rich PR
detail with reviews/comments).

Safety model, given these commands run directly on this backend process with
no sandbox:
- Every command is invoked via argv list (asyncio.create_subprocess_exec),
  never a shell string — so there is no shell-injection surface regardless of
  what characters appear in a value.
- Only a fixed, small set of operations exist (clone-then-log, clone-then-
  blame, clone-then-diff, gh pr view) - there is no "run arbitrary command"
  tool.
- Every ref/branch/path value is validated before use. This matters even with
  argv-list execution: a ref value starting with "-" could still be
  misread by git as a flag (e.g. a crafted ref named "--upload-pack=...")
  rather than a revision - a known git argument-injection class. We reject
  any value that isn't a plausible ref/path instead of passing it through.
- Each call clones into a fresh temporary directory and deletes it
  afterwards - nothing persists between requests.
- The GitHub token is passed via environment variables only (git's
  GIT_CONFIG_* mechanism, or GH_TOKEN for gh), never embedded in a URL or
  argv, so it never appears in a process listing.
"""

import asyncio
import base64
import json
import os
import re
import shutil
import tempfile
from typing import Any, Optional

CLONE_TIMEOUT = 45.0
COMMAND_TIMEOUT = 25.0
DIFF_CLONE_DEPTH = 500
LOG_CLONE_DEPTH = 200

_REF_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")
_PATH_RE = re.compile(r"^[^\-][^\x00]*$")  # must not start with "-"; no NUL bytes


class GitCliError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def _validate_ref(value: str, label: str = "ref") -> str:
    value = value.strip()
    if not value or not _REF_RE.match(value):
        raise GitCliError(f"'{value}' isn't a valid {label} (branch/tag/commit) name.")
    return value


def _validate_path(value: str) -> str:
    value = value.strip()
    if not value or not _PATH_RE.match(value) or ".." in value.split("/"):
        raise GitCliError(f"'{value}' isn't a valid file path.")
    return value


def _resolve_gh_path() -> str:
    return shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"


async def _run(
    args: list[str], cwd: Optional[str] = None, env: Optional[dict[str, str]] = None, timeout: float = COMMAND_TIMEOUT
) -> tuple[int, str, str]:
    full_env = {**os.environ, **(env or {}), "GIT_TERMINAL_PROMPT": "0"}
    try:
        proc = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd,
            env=full_env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise GitCliError(f"'{args[0]}' is not installed or not found on this server.") from exc

    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError as exc:
        proc.kill()
        await proc.wait()
        raise GitCliError(f"'{' '.join(args[:2])}' timed out after {timeout:.0f}s.") from exc

    return proc.returncode, stdout.decode("utf-8", errors="ignore"), stderr.decode("utf-8", errors="ignore")


def _auth_env(token: Optional[str]) -> dict[str, str]:
    if not token:
        return {}
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    return {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"Authorization: Basic {basic}",
    }


async def _shallow_clone(owner: str, repo: str, token: Optional[str], dest: str, depth: int) -> None:
    url = f"https://github.com/{owner}/{repo}.git"
    args = ["git", "clone", "--quiet", "--depth", str(depth), "--no-single-branch", url, dest]
    code, _out, err = await _run(args, env=_auth_env(token), timeout=CLONE_TIMEOUT)
    if code != 0:
        raise GitCliError(f"Could not clone {owner}/{repo}: {err.strip()[:300] or 'unknown git error'}")


LOG_FORMAT = "%h|%an|%ad|%s"


async def git_log_cli(
    owner: str, repo: str, token: Optional[str], ref: Optional[str] = None,
    path: Optional[str] = None, max_count: int = 20,
) -> str:
    if ref:
        ref = _validate_ref(ref)
    if path:
        path = _validate_path(path)

    with tempfile.TemporaryDirectory(prefix="ghcli_log_") as tmp:
        await _shallow_clone(owner, repo, token, tmp, depth=LOG_CLONE_DEPTH)
        args = ["git", "-C", tmp, "log", f"-n{max_count}", f"--pretty=format:{LOG_FORMAT}", "--date=iso"]
        if ref:
            args.append(ref)
        if path:
            args += ["--", path]
        code, out, err = await _run(args)
        if code != 0:
            raise GitCliError(f"git log failed: {err.strip()[:300] or 'unknown error'}")
    if not out.strip():
        return "No commits found for that ref/path."
    lines = ["Commit history (hash | author | date | message):"]
    for entry in out.strip().split("\n"):
        parts = entry.split("|", 3)
        if len(parts) == 4:
            lines.append(f"- [{parts[0]}] {parts[3]} (by {parts[1]}, {parts[2]})")
    return "\n".join(lines)


def _summarize_blame(porcelain: str, max_groups: int = 300) -> str:
    entries: list[dict[str, Any]] = []
    for line in porcelain.split("\n"):
        if not line or line.startswith("\t"):
            continue
        head, sep, rest = line.partition(" ")
        if sep and len(head) == 40 and all(c in "0123456789abcdef" for c in head):
            fields = rest.split(" ")
            line_no = int(fields[1]) if len(fields) > 1 else None
            entries.append({"sha": head, "line": line_no, "author": None, "summary": None})
        elif line.startswith("author ") and entries:
            entries[-1]["author"] = line[len("author "):]
        elif line.startswith("summary ") and entries:
            entries[-1]["summary"] = line[len("summary "):]

    if not entries:
        return "No blame information available."

    grouped: list[dict[str, Any]] = []
    for e in entries:
        if grouped and grouped[-1]["sha"] == e["sha"]:
            grouped[-1]["end"] = e["line"]
        else:
            grouped.append({"sha": e["sha"], "start": e["line"], "end": e["line"], **e})

    lines_out = ["Line-by-line authorship (line range: commit, author — commit summary):"]
    for g in grouped[:max_groups]:
        span = f"L{g['start']}" if g["start"] == g["end"] else f"L{g['start']}-{g['end']}"
        lines_out.append(f"- {span}: {g['sha'][:7]}, {g.get('author') or 'unknown'} — {g.get('summary') or ''}")
    if len(grouped) > max_groups:
        lines_out.append(f"... and {len(grouped) - max_groups} more line ranges (truncated)")
    return "\n".join(lines_out)


async def git_blame_cli(owner: str, repo: str, token: Optional[str], file_path: str, ref: Optional[str] = None) -> str:
    file_path = _validate_path(file_path)
    if ref:
        ref = _validate_ref(ref)

    with tempfile.TemporaryDirectory(prefix="ghcli_blame_") as tmp:
        await _shallow_clone(owner, repo, token, tmp, depth=LOG_CLONE_DEPTH)
        args = ["git", "-C", tmp, "blame", "--line-porcelain"]
        if ref:
            args.append(ref)
        args += ["--", file_path]
        code, out, err = await _run(args)
        if code != 0:
            raise GitCliError(f"git blame failed for '{file_path}': {err.strip()[:300] or 'unknown error'}")
    return _summarize_blame(out)


async def git_diff_cli(
    owner: str, repo: str, token: Optional[str], base_ref: str, head_ref: str,
    path: Optional[str] = None, max_chars: int = 6000,
) -> str:
    base_ref = _validate_ref(base_ref, "base ref")
    head_ref = _validate_ref(head_ref, "head ref")
    if path:
        path = _validate_path(path)

    with tempfile.TemporaryDirectory(prefix="ghcli_diff_") as tmp:
        await _shallow_clone(owner, repo, token, tmp, depth=DIFF_CLONE_DEPTH)
        args = ["git", "-C", tmp, "diff", f"{base_ref}..{head_ref}"]
        if path:
            args += ["--", path]
        code, out, err = await _run(args)
        if code != 0:
            raise GitCliError(
                f"git diff failed (note: only the last {DIFF_CLONE_DEPTH} commits are available to this "
                f"tool): {err.strip()[:300] or 'unknown error'}"
            )
    if not out.strip():
        return "No differences found between those two refs."
    truncated = len(out) > max_chars
    return out[:max_chars] + ("\n... (diff truncated for length)" if truncated else "")


async def gh_pr_details_cli(owner: str, repo: str, token: Optional[str], pr_number: int) -> str:
    gh_path = _resolve_gh_path()
    args = [
        gh_path, "pr", "view", str(pr_number),
        "--repo", f"{owner}/{repo}",
        "--json", "title,state,body,mergedAt,additions,deletions,changedFiles,reviews,comments,author",
    ]
    env = {"GH_TOKEN": token} if token else {}
    code, out, err = await _run(args, env=env, timeout=20.0)
    if code != 0:
        raise GitCliError(f"gh pr view failed for #{pr_number}: {err.strip()[:300] or 'unknown error'}")

    data = json.loads(out)
    lines = [
        f"PR #{pr_number}: {data.get('title')}",
        f"Author: {(data.get('author') or {}).get('login', 'unknown')}",
        f"State: {data.get('state')}{' (merged)' if data.get('mergedAt') else ''}",
        f"Changes: +{data.get('additions', 0)} -{data.get('deletions', 0)} across {data.get('changedFiles', 0)} files",
    ]
    body = (data.get("body") or "").strip()
    if body:
        lines.append(f"\nDescription:\n{body[:1500]}")

    reviews = data.get("reviews") or []
    if reviews:
        lines.append(f"\nReviews ({len(reviews)}):")
        for r in reviews[:15]:
            author = (r.get("author") or {}).get("login", "unknown")
            lines.append(f"- {author}: {r.get('state', 'UNKNOWN')}")

    comments = data.get("comments") or []
    if comments:
        lines.append(f"\nComments ({len(comments)}):")
        for c in comments[:15]:
            author = (c.get("author") or {}).get("login", "unknown")
            body_excerpt = (c.get("body") or "").strip().replace("\n", " ")[:200]
            lines.append(f"- {author}: {body_excerpt}")

    return "\n".join(lines)
