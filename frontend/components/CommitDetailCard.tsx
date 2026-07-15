import type { CommitDetail } from "@/lib/types";

interface CommitDetailCardProps {
  commit: CommitDetail;
}

const MAX_FILES_SHOWN = 6;

function formatDate(date: string | null): string {
  if (!date) return "";
  const parsed = new Date(date);
  if (Number.isNaN(parsed.getTime())) return "";
  return parsed.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function CommitDetailCard({ commit }: CommitDetailCardProps) {
  const visibleFiles = commit.files.slice(0, MAX_FILES_SHOWN);
  const hiddenFileCount = commit.files.length - visibleFiles.length;

  return (
    <div className="rounded-lg border border-black/10 dark:border-blue-400/15 bg-black/[0.02] dark:bg-blue-500/5 p-4">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-black dark:text-slate-100">{commit.message}</p>
        <div className="shrink-0 flex items-center gap-2 text-xs font-mono">
          <span>
            <span className="text-emerald-600 dark:text-emerald-400">+{commit.additions}</span>{" "}
            <span className="text-red-600 dark:text-red-400">-{commit.deletions}</span>
          </span>
          {commit.html_url && (
            <a
              href={commit.html_url}
              target="_blank"
              rel="noreferrer"
              className="text-blue-600 dark:text-blue-400 hover:underline"
            >
              {commit.sha.slice(0, 7)}
            </a>
          )}
        </div>
      </div>

      <p className="mt-1 text-xs text-black/50 dark:text-slate-400">
        {commit.author} &middot; {formatDate(commit.date)}
      </p>

      {commit.ai_analysis && (
        <p className="mt-2 rounded-md bg-blue-500/5 dark:bg-blue-500/10 px-2.5 py-2 text-xs text-black/70 dark:text-slate-300">
          <span className="font-medium text-blue-700 dark:text-blue-300">AI analysis:</span> {commit.ai_analysis}
        </p>
      )}

      {commit.files.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {visibleFiles.map((file) => (
            <span
              key={file.filename}
              title={`${file.status}: +${file.additions} -${file.deletions}`}
              className="rounded-full bg-black/5 dark:bg-white/10 px-2 py-0.5 text-[11px] font-mono text-black/60 dark:text-slate-400"
            >
              {file.filename}
            </span>
          ))}
          {hiddenFileCount > 0 && (
            <span className="rounded-full bg-black/5 dark:bg-white/10 px-2 py-0.5 text-[11px] text-black/50 dark:text-slate-500">
              +{hiddenFileCount} more
            </span>
          )}
        </div>
      )}
    </div>
  );
}
