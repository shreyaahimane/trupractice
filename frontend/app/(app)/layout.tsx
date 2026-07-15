"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import LoadingState from "@/components/LoadingState";
import { getCurrentUser, logout } from "@/lib/api";
import { clearActivityCache } from "@/lib/activityStore";
import type { GithubMe } from "@/lib/types";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [me, setMe] = useState<GithubMe | null>(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    let cancelled = false;

    getCurrentUser()
      .then((user) => {
        if (cancelled) return;
        if (!user) {
          router.replace("/");
          return;
        }
        setMe(user);
      })
      .finally(() => {
        if (!cancelled) setChecking(false);
      });

    return () => {
      cancelled = true;
    };
  }, [router]);

  async function handleSignOut() {
    clearActivityCache();
    await logout();
    router.replace("/");
  }

  if (checking) {
    return (
      <main className="flex-1 w-full px-4 py-10">
        <LoadingState message="Checking your session..." />
      </main>
    );
  }

  if (!me) return null;

  return (
    <main className="flex-1 w-full px-4 py-8">
      <div className="flex flex-col gap-6">
        <NavBar me={me} onSignOut={handleSignOut} />
        {me.scope_warning && (
          <div className="w-full max-w-5xl mx-auto rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-800 dark:text-amber-300">
            {me.scope_warning}
          </div>
        )}
        {children}
      </div>
    </main>
  );
}
