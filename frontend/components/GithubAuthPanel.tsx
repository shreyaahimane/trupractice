"use client";

import { useEffect, useState } from "react";
import { GITHUB_LOGIN_URL, getCurrentUser, getMyRepos, logout } from "@/lib/api";
import type { GithubMe, RepoInfo } from "@/lib/types";

interface GithubAuthPanelProps {
  onSelectRepo: (repoUrl: string) => void;
  disabled: boolean;
}

export default function GithubAuthPanel({ onSelectRepo, disabled }: GithubAuthPanelProps) {
  const [me, setMe] = useState<GithubMe | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [repos, setRepos] = useState<RepoInfo[] | null>(null);
  const [reposLoading, setReposLoading] = useState(false);
  const [reposError, setReposError] = useState<string | null>(null);

  useEffect(() => {
    getCurrentUser()
      .then(setMe)
      .finally(() => setCheckingSession(false));
  }, []);

  useEffect(() => {
    if (!me) return;

    async function loadRepos() {
      setReposLoading(true);
      setReposError(null);
      try {
        setRepos(await getMyRepos());
      } catch {
        setReposError("Could not load your repositories.");
      } finally {
        setReposLoading(false);
      }
    }

    loadRepos();
  }, [me]);

  async function handleLogout() {
    await logout();
    setMe(null);
    setRepos(null);
  }

  if (checkingSession) return null;

  if (!me) {
    return (
      <div className="w-full max-w-2xl mx-auto rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm flex items-center justify-between gap-4">
        <p className="text-sm text-black/70 dark:text-white/70">
          Sign in with GitHub to pick from your own repositories instead of pasting a URL.
        </p>
        <a
          href={GITHUB_LOGIN_URL}
          className="shrink-0 rounded-lg bg-black px-4 py-2 text-sm font-medium text-white hover:bg-black/80 dark:bg-white dark:text-black dark:hover:bg-white/80"
        >
          Sign in with GitHub
        </a>
      </div>
    );
  }

  return (
    <div className="w-full max-w-2xl mx-auto rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          {me.avatar_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={me.avatar_url}
              alt={`${me.login} avatar`}
              className="h-9 w-9 rounded-full border border-black/10 dark:border-white/15"
            />
          )}
          <div className="min-w-0">
            <p className="text-sm font-medium truncate">{me.name || me.login}</p>
            <p className="text-xs text-black/50 dark:text-white/50 truncate">@{me.login}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="shrink-0 text-xs text-black/60 dark:text-white/60 hover:underline"
        >
          Sign out
        </button>
      </div>

      <div className="mt-4 border-t border-black/10 dark:border-white/10 pt-4">
        <p className="text-xs font-medium text-black/50 dark:text-white/50 mb-2">
          Your repositories &mdash; select one to analyze
        </p>

        {reposLoading && <p className="text-sm text-black/50 dark:text-white/50">Loading repositories...</p>}
        {reposError && <p className="text-sm text-red-600 dark:text-red-400">{reposError}</p>}

        {repos && repos.length === 0 && (
          <p className="text-sm text-black/50 dark:text-white/50">No repositories found.</p>
        )}

        {repos && repos.length > 0 && (
          <ul className="flex flex-col gap-1.5 max-h-64 overflow-y-auto">
            {repos.map((repo) => (
              <li key={repo.full_name ?? repo.name}>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => onSelectRepo(repo.html_url ?? repo.full_name ?? repo.name)}
                  className="w-full flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-sm hover:bg-black/5 dark:hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <span className="flex items-center gap-2 min-w-0">
                    <span className="truncate">{repo.name}</span>
                    {repo.private && (
                      <span className="shrink-0 rounded-full bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-700 dark:text-amber-300">
                        Private
                      </span>
                    )}
                  </span>
                  <span className="shrink-0 text-xs text-black/50 dark:text-white/50">
                    {repo.language ?? "—"} · ★ {repo.stargazers_count}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
