import type {
  AnalyzeRequestBody,
  AnalyzeResponse,
  ChatMessage,
  ChatResponse,
  ChatStreamEvent,
  GithubMe,
  RepoCommitsResponse,
  RepoInfo,
  UserActivityResponse,
} from "./types";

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

export async function loginWithToken(token: string): Promise<GithubMe> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/auth/github/token`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ token }),
    });
  } catch {
    throw new ApiError(0, "Could not reach the server. Is the backend running?");
  }

  if (!response.ok) {
    let message = "Could not sign in with that token.";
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

export async function getMyActivity(): Promise<UserActivityResponse> {
  const response = await fetch(`${API_URL}/auth/github/activity`, { credentials: "include" });
  if (!response.ok) {
    let message = "Failed to analyze your activity.";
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

export async function sendChatMessage(message: string, history: ChatMessage[]): Promise<ChatResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ message, history }),
    });
  } catch {
    throw new ApiError(0, "Could not reach the chat server. Is the backend running?");
  }

  if (!response.ok) {
    let message2 = "The assistant could not respond. Please try again.";
    try {
      const data = await response.json();
      if (data?.detail) message2 = data.detail;
    } catch {
      // ignore JSON parse failure, use default message
    }
    throw new ApiError(response.status, message2);
  }

  return response.json();
}

export async function streamChatMessage(
  message: string,
  history: ChatMessage[],
  onEvent: (event: ChatStreamEvent) => void
): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ message, history }),
    });
  } catch {
    throw new ApiError(0, "Could not reach the chat server. Is the backend running?");
  }

  if (!response.ok || !response.body) {
    let detail = "The assistant could not respond. Please try again.";
    try {
      const data = await response.json();
      if (data?.detail) detail = data.detail;
    } catch {
      // ignore JSON parse failure, use default message
    }
    throw new ApiError(response.status, detail);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    // SSE frames are separated by a blank line; each frame's payload line is "data: <json>"
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      const line = frame.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;
      try {
        const parsed = JSON.parse(line.slice("data: ".length));
        onEvent(parsed);
      } catch {
        // ignore malformed SSE frame
      }
    }
  }
}

export async function getRepoCommits(repoFullName: string): Promise<RepoCommitsResponse> {
  const response = await fetch(
    `${API_URL}/auth/github/repo-commits?repo=${encodeURIComponent(repoFullName)}`,
    { credentials: "include" }
  );
  if (!response.ok) {
    let message = "Failed to load commits for this repository.";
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
