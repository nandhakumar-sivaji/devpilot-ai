import type { Metadata } from "next";
import { RunPage } from "@/features/history/history";

export const metadata: Metadata = { title: "Agent Run" };

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  return <RunPage id={(await params).id} />;
}
