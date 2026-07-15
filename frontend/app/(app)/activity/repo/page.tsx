import { Suspense } from "react";
import LoadingState from "@/components/LoadingState";
import RepoCommitsClient from "./RepoCommitsClient";

export default function RepoCommitsPage() {
  return (
    <Suspense fallback={<LoadingState message="Loading commit analysis..." />}>
      <RepoCommitsClient />
    </Suspense>
  );
}
