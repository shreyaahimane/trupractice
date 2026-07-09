import type { SkillItem } from "@/lib/types";

interface SkillCardProps {
  skills: SkillItem[];
}

const LEVEL_STYLES: Record<SkillItem["level"], string> = {
  Beginner: "bg-amber-500/10 text-amber-700 dark:text-amber-300",
  Intermediate: "bg-blue-500/10 text-blue-700 dark:text-blue-300",
  Advanced: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
};

export default function SkillCard({ skills }: SkillCardProps) {
  return (
    <div className="rounded-xl border border-black/10 dark:border-white/15 bg-white/70 dark:bg-white/5 p-5 shadow-sm">
      <h3 className="text-sm font-semibold uppercase tracking-wide text-black/60 dark:text-white/60">
        Skill card
      </h3>
      {skills.length === 0 ? (
        <p className="mt-3 text-sm text-black/50 dark:text-white/50">No skills could be inferred.</p>
      ) : (
        <ul className="mt-3 flex flex-col gap-3">
          {skills.map((item) => (
            <li key={item.skill} className="flex flex-col gap-0.5">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">{item.skill}</span>
                <span className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${LEVEL_STYLES[item.level]}`}>
                  {item.level}
                </span>
              </div>
              <p className="text-xs text-black/55 dark:text-white/55">{item.evidence}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
