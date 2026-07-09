export default function LoadingState() {
  return (
    <div className="w-full max-w-2xl mx-auto flex flex-col items-center gap-3 py-10 text-sm text-black/60 dark:text-white/60">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-blue-600 border-t-transparent" />
      <p>Fetching repository data and generating skill analysis...</p>
    </div>
  );
}
