"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import CommitDetailCard from "@/components/CommitDetailCard";
import LoadingState from "@/components/LoadingState";
import ErrorAlert from "@/components/ErrorAlert";
import { getRepoCommits, ApiError } from "@/lib/api";
import type { RepoCommitsResponse } from "@/lib/types";

const INITIAL_VISIBLE = 10;
const LOAD_MORE_STEP = 15;

export default function RepoCommitsClient() {
  const searchParams = useSearchParams();
  const repoParam = searchParams.get("repo");

  const [data, setData] = useState<RepoCommitsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [visibleCount, setVisibleCount] = useState(INITIAL_VISIBLE);

  useEffect(() => {
    let cancelled = false;

    if (!repoParam) {
      setError("No repository selected.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError(null);
    setVisibleCount(INITIAL_VISIBLE);

    getRepoCommits(repoParam)
      .then((result) => {
        if (!cancelled) setData(result);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Could not load commits for this repository.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [repoParam]);

  return (
    <section className="w-full max-w-5xl mx-auto flex flex-col gap-4">
      <div className="flex items-center gap-3 text-sm text-black/60 dark:text-slate-300">
        <Link href="/activity" className="text-blue-600 dark:text-blue-400 hover:underline">
          &larr; Commits &amp; PRs
        </Link>
        <span className="rounded-full border border-blue-400/20 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-300">
          Repository commit analysis
        </span>
      </div>

      {loading && <LoadingState message="Fetching and analyzing commits for this repository..." />}
      {error && <ErrorAlert message={error} />}

      {data && (
        <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
          <div className="flex items-center justify-between gap-3">
            <div className="min-w-0">
              <a
                href={data.repo_html_url ?? undefined}
                target="_blank"
                rel="noreferrer"
                className="text-lg font-semibold text-blue-600 dark:text-blue-400 hover:underline truncate"
              >
                {data.repo_full_name}
              </a>
              <p className="text-xs text-black/50 dark:text-slate-400 mt-0.5">
                {data.language ?? "—"} &middot; {data.total_commits} commits shown
                {data.truncated && " (most recent — more exist)"}
              </p>
            </div>
          </div>

          <div className="mt-4 flex flex-col gap-2">
            {data.commits.length === 0 ? (
              <p className="text-sm text-black/50 dark:text-slate-400">
                No commits found for this repository.
              </p>
            ) : (
              data.commits.slice(0, visibleCount).map((commit) => (
                <CommitDetailCard key={commit.sha} commit={commit} />
              ))
            )}

            {visibleCount < data.commits.length && (
              <button
                type="button"
                onClick={() => setVisibleCount((v) => v + LOAD_MORE_STEP)}
                className="self-center mt-2 text-sm text-blue-600 dark:text-blue-400 hover:underline"
              >
                Load more ({data.commits.length - visibleCount} remaining)
              </button>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
