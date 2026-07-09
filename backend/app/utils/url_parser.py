import re

_GITHUB_URL_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/"
    r"(?P<owner>[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/"
    r"(?P<repo>[A-Za-z0-9_.-]+?)"
    r"(?:\.git)?/?(?:[/?#].*)?$"
)

_SHORTHAND_RE = re.compile(
    r"^(?P<owner>[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/"
    r"(?P<repo>[A-Za-z0-9_.-]+)$"
)


def parse_github_repo_url(url: str) -> tuple[str, str]:
    """Extract (owner, repo) from a GitHub repo URL or an "owner/repo" shorthand."""
    candidate = url.strip()
    if not candidate:
        raise ValueError("Repository URL is required.")

    match = _GITHUB_URL_RE.match(candidate) or _SHORTHAND_RE.match(candidate)
    if not match:
        raise ValueError(
            "Invalid GitHub repository URL. Expected a format like "
            "https://github.com/owner/repo or owner/repo."
        )

    return match.group("owner"), match.group("repo")
