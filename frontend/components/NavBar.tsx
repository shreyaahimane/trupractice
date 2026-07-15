"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { GithubMe } from "@/lib/types";

interface NavBarProps {
  me: GithubMe;
  onSignOut: () => void;
}

const LINKS = [
  { href: "/profile", label: "Profile" },
  { href: "/activity", label: "Commits & PRs" },
  { href: "/repository", label: "Repository Analysis" },
];

export default function NavBar({ me, onSignOut }: NavBarProps) {
  const pathname = usePathname();

  return (
    <nav className="w-full max-w-5xl mx-auto flex flex-wrap items-center justify-between gap-3 rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm px-4 py-3 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <div className="flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2 min-w-0">
          {me.avatar_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={me.avatar_url}
              alt={`${me.login} avatar`}
              className="h-8 w-8 rounded-full border border-black/10 dark:border-blue-400/25"
            />
          )}
          <span className="text-sm font-medium text-black dark:text-slate-200 truncate">@{me.login}</span>
        </div>

        <div className="flex flex-wrap items-center gap-1">
          {LINKS.map((link) => {
            const active = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                  active
                    ? "bg-blue-600/10 text-blue-700 dark:bg-blue-500/15 dark:text-blue-300"
                    : "text-black/60 dark:text-slate-400 hover:bg-black/5 dark:hover:bg-blue-500/10"
                }`}
              >
                {link.label}
              </Link>
            );
          })}
        </div>
      </div>

      <button
        type="button"
        onClick={onSignOut}
        className="shrink-0 text-xs text-black/60 dark:text-slate-400 hover:underline"
      >
        Sign out
      </button>
    </nav>
  );
}
