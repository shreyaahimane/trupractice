"use client";

import { useState } from "react";

interface RepoFormProps {
  onSubmit: (repoUrl: string, githubToken: string) => void;
  loading: boolean;
}

export default function RepoForm({ onSubmit, loading }: RepoFormProps) {
  const [repoUrl, setRepoUrl] = useState("");
  const [githubToken, setGithubToken] = useState("");
  const [showToken, setShowToken] = useState(false);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!repoUrl.trim()) return;
    onSubmit(repoUrl.trim(), githubToken.trim());
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="w-full max-w-2xl mx-auto flex flex-col gap-3 rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm"
    >
      <label htmlFor="repo-url" className="text-sm font-medium">
        GitHub repository URL
      </label>
      <input
        id="repo-url"
        type="text"
        placeholder="https://github.com/owner/repo"
        value={repoUrl}
        onChange={(e) => setRepoUrl(e.target.value)}
        className="rounded-lg border border-black/15 dark:border-white/20 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
        required
      />

      <button
        type="button"
        onClick={() => setShowToken((v) => !v)}
        className="self-start text-xs text-blue-600 dark:text-blue-400 hover:underline"
      >
        {showToken ? "Hide" : "Add"} GitHub token (optional, raises rate limits)
      </button>

      {showToken && (
        <input
          id="github-token"
          type="password"
          placeholder="ghp_..."
          value={githubToken}
          onChange={(e) => setGithubToken(e.target.value)}
          className="rounded-lg border border-black/15 dark:border-white/20 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
        />
      )}

      <button
        type="submit"
        disabled={loading || !repoUrl.trim()}
        className="mt-1 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading ? "Analyzing..." : "Analyze repository"}
      </button>
    </form>
  );
}
