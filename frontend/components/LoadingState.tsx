interface LoadingStateProps {
  message?: string;
}

export default function LoadingState({ message = "Fetching repository data and generating skill analysis..." }: LoadingStateProps) {
  return (
    <div className="w-full max-w-2xl mx-auto flex flex-col items-center gap-3 py-10 text-sm text-black/60 dark:text-slate-400">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-blue-600 dark:border-blue-400 border-t-transparent" />
      <p>{message}</p>
    </div>
  );
}
