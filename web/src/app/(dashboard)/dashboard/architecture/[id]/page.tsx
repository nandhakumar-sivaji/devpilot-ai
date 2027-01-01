import type { Metadata } from "next";
import { ResultPage } from "@/features/assistants/result-page";

export const metadata: Metadata = { title: "Architecture Result" };

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <ResultPage agent="architecture" id={(await params).id} />;
}
