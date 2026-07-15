export interface GithubUserInfo {
  login: string;
  name: string | null;
  avatar_url: string | null;
  bio: string | null;
  company: string | null;
  location: string | null;
  blog: string | null;
  public_repos: number;
  followers: number;
  following: number;
  created_at: string | null;
  html_url: string | null;
}

export interface RepoInfo {
  name: string;
  full_name: string | null;
  description: string | null;
  html_url: string | null;
  stargazers_count: number;
  forks_count: number;
  watchers_count: number;
  open_issues_count: number;
  language: string | null;
  topics: string[];
  created_at: string | null;
  updated_at: string | null;
  default_branch: string | null;
  private: boolean;
}

export interface SkillItem {
  skill: string;
  level: "Beginner" | "Intermediate" | "Advanced";
  evidence: string;
}

export interface TechStack {
  languages: string[];
  frameworks: string[];
  tools: string[];
  databases: string[];
}

export interface AnalysisResult {
  skill_card: SkillItem[];
  tech_stack: TechStack;
  summary: string;
}

export interface TokenUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface AnalyzeResponse {
  user: GithubUserInfo;
  repo: RepoInfo;
  languages: Record<string, number>;
  analysis: AnalysisResult;
  token_usage: TokenUsage;
}

export interface AnalyzeRequestBody {
  repo_url: string;
}

export interface GithubMe {
  login: string;
  name: string | null;
  avatar_url: string | null;
  html_url: string | null;
  public_repos: number;
  followers: number;
  following: number;
  scope_warning?: string | null;
}

export interface CommitInfo {
  sha: string;
  message: string;
  author: string;
  date: string | null;
  html_url: string | null;
  additions: number;
  deletions: number;
}

export interface RepoActivity {
  name: string;
  full_name: string | null;
  html_url: string | null;
  language: string | null;
  commit_count: number;
  commits: CommitInfo[];
}

export interface PullRequestSummary {
  total: number;
  merged: number;
  open: number;
  closed: number;
}

export interface UserActivityResponse {
  user: GithubUserInfo;
  repos_analyzed: RepoActivity[];
  repos_owned: number;
  total_commits: number;
  pull_requests: PullRequestSummary;
  analysis: AnalysisResult;
  token_usage: TokenUsage;
}

export interface CommitFile {
  filename: string;
  additions: number;
  deletions: number;
  status: string;
}

export interface CommitDetail {
  sha: string;
  message: string;
  author: string;
  date: string | null;
  html_url: string | null;
  additions: number;
  deletions: number;
  files: CommitFile[];
  ai_analysis: string;
}

export interface RepoCommitsResponse {
  repo_name: string;
  repo_full_name: string;
  repo_html_url: string | null;
  language: string | null;
  total_commits: number;
  truncated: boolean;
  commits: CommitDetail[];
  token_usage: TokenUsage;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ChatRequestBody {
  message: string;
  history: ChatMessage[];
}

export interface ChatResponse {
  reply: string;
}

export type ChatStreamEvent =
  | { type: "tool_start"; tool: string; label: string }
  | { type: "tool_end"; tool: string }
  | { type: "token"; content: string }
  | { type: "done" }
  | { type: "error"; message: string };
