import { Skeleton } from "@/components/ui/card";

export default function Loading() {
  return (
    <div role="status" aria-label="Loading page" className="space-y-6">
      <Skeleton className="h-9 w-56" />
      <Skeleton className="h-40 w-full" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}
