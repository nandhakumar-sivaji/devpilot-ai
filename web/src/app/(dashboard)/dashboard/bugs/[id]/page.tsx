import type { Metadata } from "next";
import { ResultPage } from "@/features/assistants/result-page";

export const metadata: Metadata = { title: "Bug Investigation Result" };

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <ResultPage agent="bugs" id={(await params).id} />;
}
