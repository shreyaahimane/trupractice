import type { RepoInfo } from "@/lib/types";

interface RepoContextCardProps {
  repo: RepoInfo;
}

export default function RepoContextCard({ repo }: RepoContextCardProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
        Selected repository
      </h3>
      <div className="mt-3">
        <div className="flex items-center justify-between gap-2">
          <a
            href={repo.html_url ?? undefined}
            target="_blank"
            rel="noreferrer"
            className="text-base font-semibold text-blue-600 dark:text-blue-400 hover:underline truncate"
          >
            {repo.full_name ?? repo.name}
          </a>
          <span className="shrink-0 text-xs text-black/50 dark:text-slate-400">
            ★ {repo.stargazers_count} · ⑂ {repo.forks_count}
          </span>
        </div>
        {repo.description && (
          <p className="mt-1.5 text-sm text-black/70 dark:text-slate-300">{repo.description}</p>
        )}
        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-black/50 dark:text-slate-400">
          {repo.language && <span>Primary language: {repo.language}</span>}
          {repo.default_branch && <span>Branch: {repo.default_branch}</span>}
        </div>
        {repo.topics.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {repo.topics.map((topic) => (
              <span
                key={topic}
                className="rounded-full bg-blue-600/10 px-2 py-0.5 text-[11px] text-blue-700 dark:text-blue-300"
              >
                {topic}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
