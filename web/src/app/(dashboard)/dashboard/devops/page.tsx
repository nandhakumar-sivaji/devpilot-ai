import type { Metadata } from "next";
import { Suspense } from "react";
import { AssistantPage } from "@/features/assistants/assistant-page";

export const metadata: Metadata = { title: "DevOps Assistant" };

export default function Page() {
  return (
    <Suspense>
      <AssistantPage agent="devops" />
    </Suspense>
  );
}
