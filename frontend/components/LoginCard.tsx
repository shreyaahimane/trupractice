"use client";

import { useState } from "react";
import { GITHUB_LOGIN_URL, ApiError, loginWithToken } from "@/lib/api";

const PRIMARY_BUTTON =
  "rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm shadow-blue-950/40 transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-gradient-to-r dark:from-blue-500 dark:to-indigo-500 dark:hover:from-blue-400 dark:hover:to-indigo-400";

interface LoginCardProps {
  onAuthenticated?: () => void;
}

export default function LoginCard({ onAuthenticated }: LoginCardProps) {
  const [showSwitchHelp, setShowSwitchHelp] = useState(false);
  const [showTokenForm, setShowTokenForm] = useState(false);
  const [token, setToken] = useState("");
  const [tokenLoading, setTokenLoading] = useState(false);
  const [tokenError, setTokenError] = useState<string | null>(null);

  async function handleTokenSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = token.trim();
    if (!trimmed) return;

    setTokenLoading(true);
    setTokenError(null);
    try {
      await loginWithToken(trimmed);
      setToken("");
      onAuthenticated?.();
    } catch (err) {
      setTokenError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setTokenLoading(false);
    }
  }

  return (
    <div className="w-full max-w-2xl mx-auto rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <div className="flex items-center justify-between gap-4">
        <p className="text-sm text-black/70 dark:text-slate-300">
          Sign in with GitHub to analyze your profile, commits, pull requests, and repositories.
        </p>
        <a href={GITHUB_LOGIN_URL} className={`shrink-0 ${PRIMARY_BUTTON}`}>
          Sign in with GitHub
        </a>
      </div>
      <p className="mt-2 text-xs text-black/45 dark:text-slate-500">
        This signs in with whichever GitHub account is currently active in this browser.
      </p>

      <button
        type="button"
        onClick={() => setShowSwitchHelp((v) => !v)}
        className="mt-3 text-xs text-blue-600 dark:text-blue-400 hover:underline"
      >
        Signed in as the wrong account?
      </button>

      {showSwitchHelp && (
        <div className="mt-3 rounded-lg bg-amber-500/10 px-3 py-2.5 text-xs text-amber-800 dark:text-amber-300">
          <p className="font-medium mb-1">Switch GitHub accounts before signing in:</p>
          <ol className="list-decimal list-inside space-y-0.5">
            <li>
              Open{" "}
              <a href="https://github.com" target="_blank" rel="noopener noreferrer" className="underline">
                github.com
              </a>{" "}
              in a new tab.
            </li>
            <li>Click your avatar in the top-right corner, then click <b>Sign out</b>.</li>
            <li>Sign back in on github.com with the other account.</li>
            <li>Come back here and click <b>Sign in with GitHub</b> above.</li>
          </ol>
          <p className="mt-1 text-amber-700/80 dark:text-amber-300/70">
            (GitHub has no account-switcher for OAuth apps &mdash; it always uses whichever account is
            currently signed into github.com in this browser.)
          </p>
        </div>
      )}

      <div className="mt-4 flex items-center gap-3 text-xs text-black/40 dark:text-slate-500">
        <div className="h-px flex-1 bg-black/10 dark:bg-blue-400/15" />
        <span>OR</span>
        <div className="h-px flex-1 bg-black/10 dark:bg-blue-400/15" />
      </div>

      <div className="mt-3">
        <button
          type="button"
          onClick={() => setShowTokenForm((v) => !v)}
          className="text-xs text-blue-600 dark:text-blue-400 hover:underline"
        >
          {showTokenForm ? "Hide" : "Use a personal access token instead"}
        </button>

        {showTokenForm && (
          <form onSubmit={handleTokenSubmit} className="mt-3 flex flex-col gap-2">
            <p className="text-xs text-black/60 dark:text-slate-400">
              Paste a{" "}
              <a
                href="https://github.com/settings/tokens/new?scopes=repo,read:user&description=GitHub%20Profile%20Analyzer"
                target="_blank"
                rel="noopener noreferrer"
                className="text-blue-600 dark:text-blue-400 hover:underline"
              >
                classic personal access token
              </a>{" "}
              with <code className="rounded bg-black/5 dark:bg-white/10 px-1">repo</code> and{" "}
              <code className="rounded bg-black/5 dark:bg-white/10 px-1">read:user</code> scopes to unlock
              private repos, commits, and PRs &mdash; it&apos;s sent straight to your own backend and never
              shared with a third party.
            </p>
            <div className="flex gap-2">
              <input
                type="password"
                autoComplete="off"
                placeholder="ghp_..."
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="flex-1 rounded-lg border border-black/15 dark:border-blue-400/25 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
              />
              <button
                type="submit"
                disabled={tokenLoading || !token.trim()}
                className={`shrink-0 px-4 py-2 text-sm ${PRIMARY_BUTTON}`}
              >
                {tokenLoading ? "Verifying..." : "Continue"}
              </button>
            </div>
            {tokenError && <p className="text-xs text-red-600 dark:text-red-400">{tokenError}</p>}
          </form>
        )}
      </div>
    </div>
  );
}
