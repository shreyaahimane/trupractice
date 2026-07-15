import type { PullRequestSummary } from "@/lib/types";

interface PullRequestSummaryCardProps {
  summary: PullRequestSummary;
}

const STATS: { key: keyof PullRequestSummary; label: string }[] = [
  { key: "total", label: "Total" },
  { key: "merged", label: "Merged" },
  { key: "open", label: "Open" },
  { key: "closed", label: "Closed" },
];

export default function PullRequestSummaryCard({ summary }: PullRequestSummaryCardProps) {
  const mergeRate = summary.total > 0 ? Math.round((summary.merged / summary.total) * 100) : 0;

  return (
    <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
        Pull requests
      </h3>
      <div className="mt-3 grid grid-cols-4 gap-2">
        {STATS.map(({ key, label }) => (
          <div key={key} className="rounded-lg bg-black/5 dark:bg-blue-500/10 px-2 py-2 text-center">
            <p className="text-lg font-semibold text-black/80 dark:text-slate-100">{summary[key]}</p>
            <p className="text-xs text-black/50 dark:text-slate-400">{label}</p>
          </div>
        ))}
      </div>
      {summary.total > 0 && (
        <p className="mt-3 text-xs text-black/50 dark:text-slate-400">Merge rate: {mergeRate}%</p>
      )}
    </div>
  );
}
