import type { Metadata } from "next";
import { ResultPage } from "@/features/assistants/result-page";

export const metadata: Metadata = { title: "Code Review Result" };

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <ResultPage agent="code_review" id={(await params).id} />;
}
