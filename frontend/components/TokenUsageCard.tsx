import type { TokenUsage } from "@/lib/types";

interface TokenUsageCardProps {
  usage: TokenUsage;
}

const STATS: { key: keyof TokenUsage; label: string }[] = [
  { key: "input_tokens", label: "Input tokens" },
  { key: "output_tokens", label: "Output tokens" },
  { key: "total_tokens", label: "Total tokens" },
];

export default function TokenUsageCard({ usage }: TokenUsageCardProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
        LLM token usage
      </h3>
      <div className="mt-3 grid grid-cols-3 gap-3">
        {STATS.map(({ key, label }) => (
          <div key={key} className="rounded-lg bg-black/5 dark:bg-blue-500/10 px-3 py-2 text-center">
            <p className="text-lg font-semibold text-black/80 dark:text-slate-100">
              {usage[key].toLocaleString()}
            </p>
            <p className="text-xs text-black/50 dark:text-slate-400">{label}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
