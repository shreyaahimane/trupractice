import type { TechStack } from "@/lib/types";

interface TechStackGridProps {
  techStack: TechStack;
  languages: Record<string, number>;
}

const CATEGORY_LABELS: { key: keyof TechStack; label: string }[] = [
  { key: "frameworks", label: "Frameworks & Libraries" },
  { key: "tools", label: "Tools & Platforms" },
  { key: "databases", label: "Databases" },
];

export default function TechStackGrid({ techStack, languages }: TechStackGridProps) {
  const languageEntries = Object.entries(languages);

  return (
    <div className="rounded-xl border border-black/10 dark:border-blue-400/15 bg-white/70 dark:bg-slate-900/60 dark:backdrop-blur-sm p-5 shadow-sm dark:shadow-lg dark:shadow-blue-950/30">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-blue-300/80">
        Technology stack
      </h3>

      {languageEntries.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-medium text-black/50 dark:text-slate-400">Languages</p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {languageEntries.map(([lang, pct]) => (
              <span
                key={lang}
                className="rounded-full bg-violet-500/10 px-2.5 py-1 text-xs text-violet-700 dark:text-violet-300"
              >
                {lang} · {pct}%
              </span>
            ))}
          </div>
        </div>
      )}

      {CATEGORY_LABELS.map(({ key, label }) => {
        const items = techStack[key];
        if (!items || items.length === 0) return null;
        return (
          <div key={key} className="mt-3">
            <p className="text-xs font-medium text-black/50 dark:text-slate-400">{label}</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {items.map((item) => (
                <span
                  key={item}
                  className="rounded-full bg-black/5 dark:bg-blue-500/10 px-2.5 py-1 text-xs text-black/70 dark:text-blue-200"
                >
                  {item}
                </span>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}
