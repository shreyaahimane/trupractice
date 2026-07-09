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
    <div className="rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-white/60">
        LLM token usage
      </h3>
      <div className="mt-3 grid grid-cols-3 gap-3">
        {STATS.map(({ key, label }) => (
          <div key={key} className="rounded-lg bg-black/5 dark:bg-white/10 px-3 py-2 text-center">
            <p className="text-lg font-semibold text-black/80 dark:text-white/80">
              {usage[key].toLocaleString()}
            </p>
            <p className="text-xs text-black/50 dark:text-white/50">{label}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
