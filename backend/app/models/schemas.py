from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeRequest(BaseModel):
    repo_url: str = Field(..., min_length=1)
    github_token: Optional[str] = None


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
