interface SummaryCardProps {
  summary: string;
}

export default function SummaryCard({ summary }: SummaryCardProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-white/60">
        Skills gained summary
      </h3>
      <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-black/80 dark:text-white/80">
        {summary}
      </p>
    </div>
  );
}
