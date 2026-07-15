"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import LoginCard from "@/components/LoginCard";
import LoadingState from "@/components/LoadingState";
import ErrorAlert from "@/components/ErrorAlert";
import { ApiError, getCurrentUser } from "@/lib/api";
import { fetchActivity, getCachedActivity } from "@/lib/activityStore";

type Status = "checking" | "loggedOut" | "loadingProfile" | "error";

export default function Home() {
  const router = useRouter();
  const [status, setStatus] = useState<Status>("checking");
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  const proceedToProfile = useCallback(async () => {
    if (getCachedActivity()) {
      router.replace("/profile");
      return;
    }

    setStatus("loadingProfile");
    try {
      await fetchActivity();
      router.replace("/profile");
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not analyze your GitHub profile. Please try again."
      );
      setStatus("error");
    }
  }, [router]);

  useEffect(() => {
    let cancelled = false;

    async function run() {
      const me = await getCurrentUser().catch(() => null);
      if (cancelled) return;

      if (!me) {
        setStatus("loggedOut");
        return;
      }

      await proceedToProfile();
    }

    run();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [router, retryKey]);

  return (
    <main className="flex-1 w-full px-4 py-10">
      <div className="mx-auto max-w-5xl flex flex-col items-center gap-3 mb-10 text-center">
        <span className="rounded-full border border-blue-400/20 bg-blue-500/10 px-3 py-1 text-xs font-medium tracking-wide text-blue-300">
          AI-powered repo insights
        </span>
        <h1 className="bg-gradient-to-r from-blue-300 via-sky-200 to-indigo-300 bg-clip-text text-3xl sm:text-4xl font-bold text-transparent">
          GitHub Profile Analyzer
        </h1>
        <p className="text-sm text-slate-400 max-w-xl">
          Sign in with GitHub &mdash; or use a personal access token &mdash; to generate a full profile
          analysis, a commit &amp; pull request breakdown, and a deep dive into any repository you choose.
        </p>
      </div>

      <div className="flex flex-col gap-6">
        {status === "checking" && <LoadingState message="Checking your session..." />}
        {status === "loggedOut" && <LoginCard onAuthenticated={proceedToProfile} />}
        {status === "loadingProfile" && (
          <LoadingState message="Fetching and analyzing your GitHub profile..." />
        )}
        {status === "error" && error && (
          <div className="flex flex-col items-center gap-3">
            <ErrorAlert message={error} />
            <button
              type="button"
              onClick={() => setRetryKey((k) => k + 1)}
              className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
            >
              Try again
            </button>
          </div>
        )}
      </div>
    </main>
  );
}
