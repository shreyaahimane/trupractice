"use client";

import { useState } from "react";
import RepoForm from "@/components/RepoForm";
import GithubAuthPanel from "@/components/GithubAuthPanel";
import LoadingState from "@/components/LoadingState";
import ErrorAlert from "@/components/ErrorAlert";
import Dashboard from "@/components/Dashboard";
import { analyzeRepository, ApiError } from "@/lib/api";
import type { AnalyzeResponse } from "@/lib/types";

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);

  async function handleSubmit(repoUrl: string, githubToken: string) {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await analyzeRepository({
        repo_url: repoUrl,
        github_token: githubToken || undefined,
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex-1 w-full px-4 py-10">
      <div className="mx-auto max-w-5xl flex flex-col items-center gap-2 mb-8 text-center">
        <h1 className="text-2xl sm:text-3xl font-bold">GitHub Profile Analyzer</h1>
        <p className="text-sm text-black/60 dark:text-white/60 max-w-xl">
          Paste a public GitHub repository URL to generate a developer skill profile,
          tech stack breakdown, and a summary of the skills demonstrated in that repo.
        </p>
      </div>

      <div className="flex flex-col gap-6">
        <GithubAuthPanel onSelectRepo={(repoUrl) => handleSubmit(repoUrl, "")} disabled={loading} />
        <RepoForm onSubmit={handleSubmit} loading={loading} />
        {loading && <LoadingState />}
        {error && <ErrorAlert message={error} />}
        {result && <Dashboard data={result} />}
      </div>
    </main>
  );
}
