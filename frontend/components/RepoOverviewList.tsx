import Link from "next/link";
import type { RepoInfo } from "@/lib/types";

interface RepoOverviewListProps {
  repos: RepoInfo[];
}

export default function RepoOverviewList({ repos }: RepoOverviewListProps) {
  return (
    <div className="md:col-span-2 rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
          Repositories overview
        </h3>
        <span className="text-xs text-black/50 dark:text-slate-400">{repos.length} repositories</span>
      </div>
      <p className="mt-1 text-xs text-black/50 dark:text-slate-500">
        Select a repository to open its dedicated analysis page.
      </p>

      {repos.length === 0 ? (
        <p className="mt-3 text-sm text-black/50 dark:text-slate-400">No repositories found.</p>
      ) : (
        <ul className="mt-3 flex flex-col gap-1.5 max-h-80 overflow-y-auto">
          {repos.map((repo) => (
            <li key={repo.full_name ?? repo.name}>
              <Link
                href={`/repository?repo=${encodeURIComponent(repo.html_url ?? repo.full_name ?? repo.name)}`}
                className="w-full flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-sm text-black dark:text-slate-200 hover:bg-black/5 dark:hover:bg-blue-500/10"
              >
                <span className="flex items-center gap-2 min-w-0">
                  <span className="truncate">{repo.name}</span>
                  {repo.private && (
                    <span className="shrink-0 rounded-full bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-700 dark:text-amber-300">
                      Private
                    </span>
                  )}
                </span>
                <span className="shrink-0 text-xs text-black/50 dark:text-slate-400">
                  {repo.language ?? "—"} · ★ {repo.stargazers_count}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
