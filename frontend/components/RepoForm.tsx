"use client";

import { useState } from "react";

interface RepoFormProps {
  onSubmit: (repoUrl: string) => void;
  loading: boolean;
  initialRepoUrl?: string;
}

export default function RepoForm({ onSubmit, loading, initialRepoUrl = "" }: RepoFormProps) {
  const [repoUrl, setRepoUrl] = useState(initialRepoUrl);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!repoUrl.trim()) return;
    onSubmit(repoUrl.trim());
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="w-full max-w-2xl mx-auto flex flex-col gap-3 rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30"
    >
      <label htmlFor="repo-url" className="text-sm font-medium text-black dark:text-slate-200">
        GitHub repository URL
      </label>
      <input
        id="repo-url"
        type="text"
        placeholder="https://github.com/owner/repo"
        value={repoUrl}
        onChange={(e) => setRepoUrl(e.target.value)}
        className="rounded-lg border border-black/15 dark:border-blue-400/25 bg-transparent px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-500"
        required
      />

      <button
        type="submit"
        disabled={loading || !repoUrl.trim()}
        className="mt-1 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm shadow-blue-950/40 transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50 dark:bg-gradient-to-r dark:from-blue-500 dark:to-indigo-500 dark:hover:from-blue-400 dark:hover:to-indigo-400"
      >
        {loading ? "Analyzing..." : "Analyze repository"}
      </button>
    </form>
  );
}
