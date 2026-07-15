import { Suspense } from "react";
import LoadingState from "@/components/LoadingState";
import RepositoryPageClient from "./RepositoryPageClient";

export default function RepositoryPage() {
  return (
    <Suspense fallback={<LoadingState message="Loading repository analysis..." />}>
      <RepositoryPageClient />
    </Suspense>
  );
}
