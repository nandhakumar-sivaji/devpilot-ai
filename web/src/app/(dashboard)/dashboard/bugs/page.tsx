import type { Metadata } from "next";
import { Suspense } from "react";
import { AssistantPage } from "@/features/assistants/assistant-page";

export const metadata: Metadata = { title: "Bug Investigation" };

export default function Page() {
  return (
    <Suspense>
      <AssistantPage agent="bugs" />
    </Suspense>
  );
}
