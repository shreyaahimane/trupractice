import type { AnalyzeRequestBody, AnalyzeResponse, GithubMe, RepoInfo } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const GITHUB_LOGIN_URL = `${API_URL}/auth/github`;

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function analyzeRepository(body: AnalyzeRequestBody): Promise<AnalyzeResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Could not reach the analysis server. Is the backend running?");
  }

  if (!response.ok) {
    let message = `Request failed with status ${response.status}.`;
    try {
      const data = await response.json();
      if (data?.detail) message = data.detail;
    } catch {
      // ignore JSON parse failure, use default message
    }
    throw new ApiError(response.status, message);
  }

  return response.json();
}

export async function getCurrentUser(): Promise<GithubMe | null> {
  const response = await fetch(`${API_URL}/auth/github/me`, { credentials: "include" });
  if (response.status === 401) return null;
  if (!response.ok) throw new ApiError(response.status, "Failed to check login status.");
  return response.json();
}

export async function getMyRepos(): Promise<RepoInfo[]> {
  const response = await fetch(`${API_URL}/auth/github/repos`, { credentials: "include" });
  if (!response.ok) throw new ApiError(response.status, "Failed to load your repositories.");
  return response.json();
}

export async function logout(): Promise<void> {
  await fetch(`${API_URL}/auth/github/logout`, { method: "POST", credentials: "include" });
}
