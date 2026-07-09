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
    <div className="rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-white/60">
        Technology stack
      </h3>

      {languageEntries.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-medium text-black/50 dark:text-white/50">Languages</p>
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
            <p className="text-xs font-medium text-black/50 dark:text-white/50">{label}</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {items.map((item) => (
                <span
                  key={item}
                  className="rounded-full bg-black/5 dark:bg-white/10 px-2.5 py-1 text-xs text-black/70 dark:text-white/70"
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
