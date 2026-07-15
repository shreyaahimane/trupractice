"use client";

import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import RepoForm from "@/components/RepoForm";
import LoadingState from "@/components/LoadingState";
import ErrorAlert from "@/components/ErrorAlert";
import Dashboard from "@/components/Dashboard";
import { analyzeRepository, ApiError } from "@/lib/api";
import type { AnalyzeResponse } from "@/lib/types";

export default function RepositoryPageClient() {
  const searchParams = useSearchParams();
  const repoParam = searchParams.get("repo");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [autoAnalyzedFor, setAutoAnalyzedFor] = useState<string | null>(null);
  const latestRequestId = useRef(0);

  async function handleSubmit(repoUrl: string) {
    // Guards against overlapping submissions (double-click, the auto-analyze
    // effect re-firing, etc.) leaving a stale error/result from an earlier,
    // slower request stuck on screen alongside a later one's outcome.
    const requestId = ++latestRequestId.current;
    const isStale = () => latestRequestId.current !== requestId;

    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await analyzeRepository({ repo_url: repoUrl });
      if (!isStale()) setResult(data);
    } catch (err) {
      if (!isStale()) {
        setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
      }
    } finally {
      if (!isStale()) setLoading(false);
    }
  }

  useEffect(() => {
    if (repoParam && repoParam !== autoAnalyzedFor) {
      setAutoAnalyzedFor(repoParam);
      handleSubmit(repoParam);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [repoParam]);

  return (
    <section className="w-full max-w-5xl mx-auto flex flex-col gap-6">
      <div className="flex items-center gap-2 text-sm text-black/60 dark:text-slate-300">
        <span className="rounded-full border border-blue-400/20 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-300">
          Repository analysis
        </span>
        <span>Pick or paste a repository to analyze &mdash; only that repository&apos;s data is shown below.</span>
      </div>

      <RepoForm onSubmit={handleSubmit} loading={loading} initialRepoUrl={repoParam ?? ""} />
      {loading && <LoadingState message="Fetching repository data and generating skill analysis..." />}
      {error && <ErrorAlert message={error} />}
      {result && <Dashboard data={result} />}
    </section>
  );
}
