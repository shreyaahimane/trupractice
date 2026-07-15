"use client";

import { useEffect, useState } from "react";
import RepoActivityList from "@/components/RepoActivityList";
import PullRequestSummaryCard from "@/components/PullRequestSummaryCard";
import LoadingState from "@/components/LoadingState";
import ErrorAlert from "@/components/ErrorAlert";
import { fetchActivity } from "@/lib/activityStore";
import type { UserActivityResponse } from "@/lib/types";

export default function ActivityPage() {
  const [activity, setActivity] = useState<UserActivityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    fetchActivity()
      .then((data) => {
        if (!cancelled) setActivity(data);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load your commit and pull request analysis.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <LoadingState message="Loading your commit and pull request analysis..." />;
  if (error) return <ErrorAlert message={error} />;
  if (!activity) return null;

  return (
    <section className="w-full max-w-5xl mx-auto flex flex-col gap-4">
      <div className="flex items-center gap-2 text-sm text-black/60 dark:text-slate-300">
        <span className="rounded-full border border-blue-400/20 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-300">
          Commit &amp; PR analysis
        </span>
        <span>
          Aggregated across {activity.repos_analyzed.length} of @{activity.user.login}&apos;s repositories
          &mdash; not tied to any single selected repository.
        </span>
      </div>

      <PullRequestSummaryCard summary={activity.pull_requests} />
      <RepoActivityList
        repos={activity.repos_analyzed}
        reposOwned={activity.repos_owned}
        totalCommits={activity.total_commits}
      />
    </section>
  );
}
