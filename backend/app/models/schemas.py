from typing import Literal, Optional

try:
    from pydantic import BaseModel, ConfigDict, Field
except ImportError:  # pragma: no cover - fallback for environments without pydantic
    class ConfigDict(dict):
        """Fallback ConfigDict used to keep schema definitions importable."""

    class BaseModel:
        model_config = {}

        def __init__(self, **data):
            annotations = getattr(type(self), "__annotations__", {})
            for name, annotation in annotations.items():
                if name in data:
                    setattr(self, name, data[name])
                elif hasattr(type(self), name):
                    default = getattr(type(self), name)
                    if default is ...:
                        raise TypeError(f"Missing required field: {name}")
                    setattr(self, name, default)

        def model_dump(self):
            return {key: value for key, value in self.__dict__.items() if not key.startswith("_")}

    def Field(default=..., **_kwargs):
        return default


class AnalyzeRequest(BaseModel):
    repo_url: str = Field(..., min_length=1)
    github_token: Optional[str] = None


class TokenLoginRequest(BaseModel):
    token: str = Field(..., min_length=1)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    reply: str


class GithubUserInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    login: str
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    blog: Optional[str] = None
    public_repos: int = 0
    followers: int = 0
    following: int = 0
    created_at: Optional[str] = None
    html_url: Optional[str] = None


class RepoInfo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    full_name: Optional[str] = None
    description: Optional[str] = None
    html_url: Optional[str] = None
    stargazers_count: int = 0
    forks_count: int = 0
    watchers_count: int = 0
    open_issues_count: int = 0
    language: Optional[str] = None
    topics: list[str] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    default_branch: Optional[str] = None
    private: bool = False


class SkillItem(BaseModel):
    skill: str
    level: str
    evidence: str


class TechStack(BaseModel):
    languages: list[str] = Field(default_factory=list)
    frameworks: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    databases: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    skill_card: list[SkillItem]
    tech_stack: TechStack
    summary: str


class TokenUsage(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class AnalyzeResponse(BaseModel):
    user: GithubUserInfo
    repo: RepoInfo
    languages: dict[str, float]
    analysis: AnalysisResult
    token_usage: TokenUsage


class CommitInfo(BaseModel):
    sha: str
    message: str
    author: str
    date: Optional[str] = None
    html_url: Optional[str] = None
    additions: int = 0
    deletions: int = 0


class RepoActivity(BaseModel):
    name: str
    full_name: Optional[str] = None
    html_url: Optional[str] = None
    language: Optional[str] = None
    commit_count: int = 0
    commits: list[CommitInfo] = Field(default_factory=list)


class CommitFile(BaseModel):
    filename: str
    additions: int = 0
    deletions: int = 0
    status: str = ""


class CommitDetail(BaseModel):
    sha: str
    message: str
    author: str
    date: Optional[str] = None
    html_url: Optional[str] = None
    additions: int = 0
    deletions: int = 0
    files: list[CommitFile] = Field(default_factory=list)
    ai_analysis: str = ""


class RepoCommitsResponse(BaseModel):
    repo_name: str
    repo_full_name: str
    repo_html_url: Optional[str] = None
    language: Optional[str] = None
    total_commits: int
    truncated: bool = False
    commits: list[CommitDetail]
    token_usage: TokenUsage


class PullRequestSummary(BaseModel):
    total: int = 0
    merged: int = 0
    open: int = 0
    closed: int = 0


class UserActivityResponse(BaseModel):
    user: GithubUserInfo
    repos_analyzed: list[RepoActivity]
    repos_owned: int
    total_commits: int
    pull_requests: PullRequestSummary
    analysis: AnalysisResult
    token_usage: TokenUsage
