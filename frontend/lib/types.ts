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
  github_token?: string;
}

export interface GithubMe {
  login: string;
  name: string | null;
  avatar_url: string | null;
  html_url: string | null;
  public_repos: number;
  followers: number;
  following: number;
}
