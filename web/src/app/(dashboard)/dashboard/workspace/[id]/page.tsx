import type { Metadata } from "next";
import { WorkspaceChat } from "@/features/workspace/chat";

export const metadata: Metadata = { title: "Conversation" };

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <WorkspaceChat key={id} id={id} />;
}
