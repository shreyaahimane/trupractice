import type { GithubUserInfo, RepoInfo } from "@/lib/types";

interface UserInfoCardProps {
  user: GithubUserInfo;
  repo: RepoInfo;
}

function StatItem({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="flex flex-col items-center">
      <span className="text-base font-semibold">{value}</span>
      <span className="text-xs text-black/50 dark:text-white/50">{label}</span>
    </div>
  );
}

export default function UserInfoCard({ user, repo }: UserInfoCardProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm">
      <div className="flex items-start gap-4">
        {user.avatar_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={user.avatar_url}
            alt={`${user.login} avatar`}
            className="h-16 w-16 rounded-full border border-black/10 dark:border-white/15"
          />
        )}
        <div className="flex-1 min-w-0">
          <h2 className="text-lg font-semibold truncate">{user.name || user.login}</h2>
          <a
            href={user.html_url ?? undefined}
            target="_blank"
            rel="noreferrer"
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
          >
            @{user.login}
          </a>
          {user.bio && <p className="mt-1 text-sm text-black/70 dark:text-white/70">{user.bio}</p>}
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-black/50 dark:text-white/50">
            {user.company && <span>{user.company}</span>}
            {user.location && <span>{user.location}</span>}
          </div>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2 border-t border-black/10 dark:border-white/10 pt-4">
        <StatItem label="Repos" value={user.public_repos} />
        <StatItem label="Followers" value={user.followers} />
        <StatItem label="Following" value={user.following} />
      </div>

      <div className="mt-4 rounded-lg bg-black/5 dark:bg-white/5 p-3">
        <div className="flex items-center justify-between gap-2">
          <a
            href={repo.html_url ?? undefined}
            target="_blank"
            rel="noreferrer"
            className="text-sm font-medium text-blue-600 dark:text-blue-400 hover:underline truncate"
          >
            {repo.full_name ?? repo.name}
          </a>
          <span className="shrink-0 text-xs text-black/50 dark:text-white/50">
            ★ {repo.stargazers_count} · ⑂ {repo.forks_count}
          </span>
        </div>
        {repo.description && (
          <p className="mt-1 text-xs text-black/60 dark:text-white/60">{repo.description}</p>
        )}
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
