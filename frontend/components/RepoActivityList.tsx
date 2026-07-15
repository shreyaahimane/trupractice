import Link from "next/link";
import type { RepoActivity } from "@/lib/types";

interface RepoActivityListProps {
  repos: RepoActivity[];
  reposOwned: number;
  totalCommits: number;
}

function repoKey(repo: RepoActivity): string {
  return repo.full_name ?? repo.name;
}

export default function RepoActivityList({ repos, reposOwned, totalCommits }: RepoActivityListProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
          Commit activity
        </h3>
        <span className="text-xs text-black/50 dark:text-slate-400">
          {totalCommits} commits &middot; {repos.length}/{reposOwned} repos analyzed
        </span>
      </div>
      <p className="mt-1 text-xs text-black/50 dark:text-slate-500">
        Click a repository to see its full commit-by-commit analysis.
      </p>

      {repos.length === 0 ? (
        <p className="mt-3 text-sm text-black/50 dark:text-slate-400">No commit activity found.</p>
      ) : (
        <ul className="mt-3 flex flex-col gap-2">
          {repos.map((repo) => {
            const key = repoKey(repo);
            const pct = totalCommits > 0 ? Math.round((repo.commit_count / totalCommits) * 100) : 0;
            const hasCommits = repo.commit_count > 0;

            const row = (
              <div className="flex flex-col gap-1 py-1">
                <div className="flex items-center justify-between gap-2 text-sm">
                  <span className="truncate font-medium text-blue-600 dark:text-blue-400">{repo.name}</span>
                  <span className="shrink-0 text-xs text-black/50 dark:text-slate-400">
                    {repo.language ?? "—"} &middot; {repo.commit_count} commits
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-black/5 dark:bg-blue-500/10">
                  <div
                    className="h-full rounded-full bg-blue-600 dark:bg-gradient-to-r dark:from-blue-500 dark:to-sky-400"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );

            return (
              <li key={key}>
                {hasCommits ? (
                  <Link
                    href={`/activity/repo?repo=${encodeURIComponent(repo.full_name ?? repo.name)}`}
                    className="block rounded-lg px-2 -mx-2 hover:bg-black/5 dark:hover:bg-blue-500/10"
                  >
                    {row}
                  </Link>
                ) : (
                  <div className="px-2 -mx-2 opacity-60">{row}</div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
