import type { Metadata } from "next";
import { PageHeader } from "@/components/dashboard/shell";
import { RepositoryManager } from "@/features/repositories/repository-manager";

export const metadata: Metadata = { title: "Repositories" };

export default function Page() {
  return (
    <>
      <PageHeader
        title="Repositories"
        description="GitHub repositories that belong to this workspace."
      />
      <RepositoryManager />
    </>
  );
}
