"use client";

import { useEffect, useState } from "react";
import ProfileCard from "@/components/ProfileCard";
import RepoOverviewList from "@/components/RepoOverviewList";
import TechStackGrid from "@/components/TechStackGrid";
import SkillCard from "@/components/SkillCard";
import SummaryCard from "@/components/SummaryCard";
import LoadingState from "@/components/LoadingState";
import ErrorAlert from "@/components/ErrorAlert";
import ChatWidget from "@/components/ChatWidget";
import { getMyRepos } from "@/lib/api";
import { fetchActivity } from "@/lib/activityStore";
import type { RepoInfo, UserActivityResponse } from "@/lib/types";

function computeLanguageBreakdown(repos: RepoInfo[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const repo of repos) {
    if (repo.language) counts[repo.language] = (counts[repo.language] ?? 0) + 1;
  }
  const total = Object.values(counts).reduce((sum, count) => sum + count, 0);
  if (total === 0) return {};
  return Object.fromEntries(
    Object.entries(counts).map(([lang, count]) => [lang, Math.round((count / total) * 1000) / 10])
  );
}

export default function ProfilePage() {
  const [repos, setRepos] = useState<RepoInfo[] | null>(null);
  const [activity, setActivity] = useState<UserActivityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      setLoading(true);
      setError(null);
      try {
        const [repoList, activityData] = await Promise.all([getMyRepos(), fetchActivity()]);
        if (cancelled) return;
        setRepos(repoList);
        setActivity(activityData);
      } catch {
        if (!cancelled) setError("Could not load your GitHub profile analysis.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    run();
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) return <LoadingState message="Loading your GitHub profile analysis..." />;
  if (error) return <ErrorAlert message={error} />;
  if (!repos || !activity) return null;

  const languages = computeLanguageBreakdown(repos);

  return (
    <section className="w-full max-w-5xl mx-auto flex flex-col gap-4">
      <ChatWidget />
      <div className="flex items-center gap-2 text-sm text-black/60 dark:text-slate-300">
        <span className="rounded-full border border-blue-400/20 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-300">
          Profile analysis
        </span>
        <span>Your GitHub profile, repositories, and overall skills &mdash; not tied to any single repository.</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <ProfileCard user={activity.user} label="Your GitHub profile" totalRepos={repos.length} />
        <RepoOverviewList repos={repos} />
        <TechStackGrid
          techStack={{ languages: [], frameworks: [], tools: [], databases: [] }}
          languages={languages}
        />
        <SkillCard skills={activity.analysis.skill_card} />
        <SummaryCard summary={activity.analysis.summary} />
      </div>
    </section>
  );
}
