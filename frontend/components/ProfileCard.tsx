import type { GithubUserInfo } from "@/lib/types";

interface ProfileCardProps {
  user: GithubUserInfo;
  label?: string;
  /** Total repos (public + private) accessible via the OAuth token. Falls back to public_repos if not provided. */
  totalRepos?: number;
}

function StatItem({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="flex flex-col items-center">
      <span className="text-base font-semibold text-black dark:text-slate-100">{value}</span>
      <span className="text-xs text-black/50 dark:text-slate-400">{label}</span>
    </div>
  );
}

export default function ProfileCard({ user, label = "GitHub profile", totalRepos }: ProfileCardProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
        {label}
      </h3>
      <div className="mt-3 flex items-start gap-4">
        {user.avatar_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={user.avatar_url}
            alt={`${user.login} avatar`}
            className="h-16 w-16 rounded-full border border-black/10 dark:border-blue-400/25"
          />
        )}
        <div className="flex-1 min-w-0">
          <h2 className="text-lg font-semibold truncate text-black dark:text-slate-100">
            {user.name || user.login}
          </h2>
          <a
            href={user.html_url ?? undefined}
            target="_blank"
            rel="noreferrer"
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
          >
            @{user.login}
          </a>
          {user.bio && <p className="mt-1 text-sm text-black/70 dark:text-slate-300">{user.bio}</p>}
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-black/50 dark:text-slate-400">
            {user.company && <span>{user.company}</span>}
            {user.location && <span>{user.location}</span>}
          </div>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2 border-t border-black/10 dark:border-blue-400/10 pt-4">
        <StatItem label="Repos" value={totalRepos ?? user.public_repos} />
        <StatItem label="Followers" value={user.followers} />
        <StatItem label="Following" value={user.following} />
      </div>
    </div>
  );
}
